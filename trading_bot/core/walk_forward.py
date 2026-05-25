"""Walk-forward analysis: train on in-sample, test on out-of-sample windows."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

import numpy as np
import pandas as pd

from ..config import BacktestConfig
from .engine import BacktestEngine, BacktestResult
from .metrics import MetricsResult, compute_metrics


@dataclass
class WalkForwardWindow:
    """One train/test window."""

    train_start: Any
    train_end: Any
    test_start: Any
    test_end: Any
    train_result: Optional[BacktestResult] = None
    test_result: Optional[BacktestResult] = None
    train_metrics: Optional[MetricsResult] = None
    test_metrics: Optional[MetricsResult] = None
    params: dict = field(default_factory=dict)


@dataclass
class WalkForwardResult:
    """Aggregated walk-forward results."""

    windows: List[WalkForwardWindow] = field(default_factory=list)
    oos_returns: np.ndarray = field(default_factory=lambda: np.array([]))
    oos_equity: np.ndarray = field(default_factory=lambda: np.array([]))
    combined_metrics: Optional[MetricsResult] = None

    @property
    def n_windows(self) -> int:
        return len(self.windows)


def run_walk_forward(
    df: pd.DataFrame,
    cfg: BacktestConfig,
    strategy_factory: Callable[[BacktestConfig, dict], Any],
    param_grid: Optional[List[dict]] = None,
    progress_callback: Optional[Callable] = None,
) -> WalkForwardResult:
    """Run walk-forward analysis.

    Parameters
    ----------
    df : pd.DataFrame
        Full historical DataFrame with indicators.
    cfg : BacktestConfig
        Base configuration.
    strategy_factory : callable
        ``strategy_factory(cfg, params)`` returns a strategy instance.
    param_grid : list of dict, optional
        Parameter sets to search on each training window. If ``None``,
        runs with the base config only (no optimisation).
    progress_callback : callable, optional
        Called with ``(window_idx, n_windows, status)`` for progress reporting.

    Returns
    -------
    WalkForwardResult
    """
    result = WalkForwardResult()

    # Generate windows
    windows = _create_windows(df, cfg)
    if not windows:
        return result

    all_oos_eq = []
    all_oos_ts = []

    for w_idx, (train_df, test_df) in enumerate(windows):
        if progress_callback:
            progress_callback(w_idx, len(windows), "training")

        # --- Parameter search on training set ---
        best_params: dict = {}
        best_metric = -float("inf")

        param_candidates = param_grid or [{}]
        for params in param_candidates:
            strat = strategy_factory(cfg, params)
            engine = BacktestEngine(cfg, strat)
            tr = engine.run(train_df)
            tm = compute_metrics(tr)
            # Use Sharpe as optimisation objective
            if tm.sharpe_ratio > best_metric:
                best_metric = tm.sharpe_ratio
                best_params = params

        wf = WalkForwardWindow(
            train_start=train_df.index[0],
            train_end=train_df.index[-1],
            test_start=test_df.index[0],
            test_end=test_df.index[-1],
            params=best_params,
        )

        # --- Train result (in-sample) ---
        strat_train = strategy_factory(cfg, best_params)
        wf.train_result = BacktestEngine(cfg, strat_train).run(train_df)
        wf.train_metrics = compute_metrics(wf.train_result)

        # --- Test result (out-of-sample) ---
        strat_test = strategy_factory(cfg, best_params)
        if progress_callback:
            progress_callback(w_idx, len(windows), "testing")
        wf.test_result = BacktestEngine(cfg, strat_test).run(test_df)
        wf.test_metrics = compute_metrics(wf.test_result)

        result.windows.append(wf)
        all_oos_eq.append(wf.test_result.equity_curve)
        all_oos_ts.extend(wf.test_result.timestamps)

    # --- Combine OOS equity ---
    if all_oos_eq:
        result.oos_equity = np.concatenate(all_oos_eq)
    if all_oos_ts:
        # Build a single BacktestResult from concatenated OOS segments
        oos_timestamps = all_oos_ts
        oos_start = oos_timestamps[0]

        all_oos_trades = []
        for w in result.windows:
            all_oos_trades.extend(w.test_result.closed_trades)

        # Normalise equity to start at initial_capital
        oos_eq = result.oos_equity.copy()
        result.oos_equity = oos_eq

        combined = BacktestResult(
            timestamps=oos_timestamps,
            equity_curve=oos_eq,
            closed_trades=all_oos_trades,
            initial_capital=cfg.initial_capital,
        )
        result.combined_metrics = compute_metrics(combined)

    return result


def _create_windows(df: pd.DataFrame, cfg: BacktestConfig) -> list:
    """Split *df* into (train, test) windows for walk-forward."""
    train_days = cfg.wf_train_years * 252
    test_days = cfg.wf_test_years * 252

    if len(df) < train_days + test_days:
        return []

    windows = []
    start = 0
    while start + train_days + test_days <= len(df):
        train = df.iloc[start: start + train_days]
        test = df.iloc[start + train_days: start + train_days + test_days]
        if len(train) < cfg.wf_min_train_bars:
            break
        windows.append((train, test))
        # Slide forward by test_days (non-overlapping)
        start += test_days

    return windows
