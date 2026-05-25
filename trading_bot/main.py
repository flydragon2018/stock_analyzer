"""CLI entry point for the trading bot backtesting system.

Usage:
    python -m trading_bot.main --symbol SPY --from 2020-01-01
    python -m trading_bot.main --symbol AAPL --walk-forward
    python -m trading_bot.main --symbol QQQ --detect-regime
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime

import numpy as np
import matplotlib
import matplotlib.pyplot as plt
import pandas as pd

matplotlib.use("Agg")  # non-interactive backend

from .config import BacktestConfig
from .core.data import download_data
from .core.engine import BacktestEngine
from .core.metrics import compute_metrics, print_metrics
from .core.walk_forward import run_walk_forward
from .regime.detector import HMMRegimeDetector
from .strategies.v5_strategy import V5Strategy


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="V6 Trading Bot Backtest System",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--symbol", default="SPY", help="Ticker symbol")
    parser.add_argument("--from", dest="data_start", default="2018-01-01", help="Start date")
    parser.add_argument("--to", dest="data_end", default="", help="End date (default = today)")
    parser.add_argument("--capital", type=float, default=100_000, help="Initial capital")
    parser.add_argument("--walk-forward", action="store_true", help="Run walk-forward analysis")
    parser.add_argument("--detect-regime", action="store_true", help="Run regime detection")
    parser.add_argument("--plot", action="store_true", help="Save equity curve plot")
    parser.add_argument("--no-run", action="store_true", help="Skip backtest, data only")
    parser.add_argument("--progress", action="store_true", help="Show progress messages")
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    cfg = BacktestConfig(
        initial_capital=args.capital,
        data_start=args.data_start,
        data_end=args.data_end,
    )

    # --- 1. Data ---
    print(f"Downloading data for {args.symbol} ...")
    df = download_data(args.symbol, cfg)
    print(f"  -> {len(df)} bars from {df.index[0].date()} to {df.index[-1].date()}")

    if args.no_run:
        return

    # --- 2. Regime detection (optional) ---
    if args.detect_regime:
        print("\n--- Regime Detection ---")
        detector = HMMRegimeDetector(n_regimes=3)
        reg_result = detector.predict(df)
        print(f"  Regime counts: {reg_result.regime_counts}")
        print(f"  Current regime: {reg_result.current_regime} (0=bear, 1=range, 2=bull)")
        # Append regimes to DataFrame for reference
        df = df.copy()
        df["regime"] = reg_result.regimes

    # --- 3. Strategy ---
    strategy = V5Strategy(cfg)

    # --- 4. Run ---
    if args.walk_forward:
        print("\n--- Walk-Forward Analysis ---")
        _progress("Walk-forward", args.progress)
        result = run_walk_forward(
            df, cfg,
            strategy_factory=lambda c, p: V5Strategy(c),
            progress_callback=_make_progress_cb(args.progress),
        )
        print(f"  Windows: {result.n_windows}")
        if result.combined_metrics:
            print(print_metrics(result.combined_metrics))
        else:
            print("  Walk-forward returned no results (too little data?).")
            return
        metrics = result.combined_metrics
    else:
        print("\n--- Single Backtest ---")
        engine = BacktestEngine(cfg, strategy)
        result = engine.run(df)
        metrics = compute_metrics(result)
        print(print_metrics(metrics))

    # --- 5. Plot (optional) ---
    if args.plot:
        _plot_results(df, result.equity_curve, metrics.drawdown_curve, args.symbol)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _progress(msg: str, verbose: bool) -> None:
    if verbose:
        print(f"  {msg}")


def _make_progress_cb(verbose: bool):
    if not verbose:
        return None

    def cb(idx: int, total: int, status: str) -> None:
        print(f"  Window {idx + 1}/{total} [{status}]")

    return cb


def _plot_results(df: pd.DataFrame, equity: np.ndarray, drawdown: np.ndarray, symbol: str) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
    dates = df.index[: len(equity)]

    # Price
    axes[0].plot(df.index, df["close"], label=f"{symbol} Close", color="black", linewidth=1)
    axes[0].set_ylabel("Price ($)")
    axes[0].legend(loc="upper left")
    axes[0].grid(True, alpha=0.3)

    # Equity curve
    axes[1].plot(dates, equity, label="Equity", color="blue", linewidth=1.5)
    axes[1].axhline(y=equity[0], color="gray", linestyle="--", alpha=0.5)
    axes[1].set_ylabel("Portfolio Value ($)")
    axes[1].legend(loc="upper left")
    axes[1].grid(True, alpha=0.3)

    # Drawdown
    axes[2].fill_between(dates, 0, drawdown * 100, color="red", alpha=0.3)
    axes[2].set_ylabel("Drawdown (%)")
    axes[2].set_xlabel("Date")
    axes[2].grid(True, alpha=0.3)

    fig.suptitle(f"{symbol} — Backtest Results", fontsize=14)
    plt.tight_layout()
    fname = f"backtest_{symbol}.png"
    fig.savefig(fname, dpi=150)
    print(f"\n  Plot saved to {fname}")


if __name__ == "__main__":
    main()
