"""Performance metrics computation from a BacktestResult."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

import numpy as np
import pandas as pd

from .engine import BacktestResult, ClosedTrade


@dataclass
class MetricsResult:
    """Aggregate performance metrics."""

    # --- Return ---
    total_return_pct: float = 0.0
    cagr_pct: float = 0.0
    avg_annual_return_pct: float = 0.0

    # --- Risk ---
    volatility_pct: float = 0.0
    max_drawdown_pct: float = 0.0
    max_drawdown_duration_days: int = 0

    # --- Risk-adjusted ---
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    calmar_ratio: float = 0.0

    # --- Trade stats ---
    total_trades: int = 0
    win_count: int = 0
    loss_count: int = 0
    win_rate_pct: float = 0.0
    profit_factor: float = 0.0
    avg_win_pct: float = 0.0
    avg_loss_pct: float = 0.0
    expectancy: float = 0.0
    avg_trade_duration: str = "0"
    max_consecutive_wins: int = 0
    max_consecutive_losses: int = 0

    # --- Raw data for plotting ---
    equity_curve: np.ndarray = field(default_factory=lambda: np.array([]))
    drawdown_curve: np.ndarray = field(default_factory=lambda: np.array([]))
    monthly_returns: pd.Series = field(default_factory=pd.Series)
    trades: List[ClosedTrade] = field(default_factory=list)


def compute_metrics(result: BacktestResult, risk_free_rate: float = 0.05) -> MetricsResult:
    """Compute all performance metrics from a backtest result."""
    m = MetricsResult()

    eq = result.equity_curve
    initial = result.initial_capital
    m.equity_curve = eq
    m.trades = result.closed_trades

    # --- Daily returns ---
    daily_returns = result.returns
    if len(daily_returns) == 0:
        return m

    n_days = len(daily_returns)
    years = n_days / 252.0

    # --- Total return ---
    final = eq[-1]
    m.total_return_pct = (final / initial - 1) * 100

    # --- CAGR ---
    if years > 0 and initial > 0:
        m.cagr_pct = ((final / initial) ** (1 / years) - 1) * 100

    # --- Volatility (annualized) ---
    m.volatility_pct = float(np.std(daily_returns, ddof=1) * np.sqrt(252) * 100)

    # --- Sharpe ---
    excess = daily_returns - risk_free_rate / 252
    if np.std(daily_returns, ddof=1) > 0:
        m.sharpe_ratio = float(
            np.mean(excess) / np.std(daily_returns, ddof=1) * np.sqrt(252)
        )

    # --- Sortino ---
    downside = daily_returns[daily_returns < 0]
    if len(downside) > 0:
        downside_std = np.std(downside, ddof=1) * np.sqrt(252)
        if downside_std > 0:
            annual_excess = np.mean(excess) * 252
            m.sortino_ratio = float(annual_excess / downside_std)

    # --- Drawdown ---
    peak = np.maximum.accumulate(eq)
    dd = (eq - peak) / peak
    m.drawdown_curve = dd
    m.max_drawdown_pct = float(np.min(dd)) * 100

    # --- Max drawdown duration (in trading days) ---
    dd_series = pd.Series(dd)
    is_max = (dd_series == 0).astype(int)
    # Find longest stretch without a new peak
    dd_start = 0
    max_dur = 0
    current_start = None
    for t in range(len(dd_series)):
        if dd_series.iloc[t] < 0 and current_start is None:
            current_start = t
        elif dd_series.iloc[t] == 0 and current_start is not None:
            dur = t - current_start
            if dur > max_dur:
                max_dur = dur
                dd_start = current_start
            current_start = None
    if current_start is not None:
        dur = len(dd_series) - current_start
        if dur > max_dur:
            max_dur = dur
    m.max_drawdown_duration_days = max_dur

    # --- Calmar ---
    if m.max_drawdown_pct != 0:
        m.calmar_ratio = float(m.cagr_pct / abs(m.max_drawdown_pct))
    else:
        m.calmar_ratio = float("inf") if m.cagr_pct > 0 else 0.0

    # --- Trade statistics ---
    trades = result.closed_trades
    m.total_trades = len(trades)

    if trades:
        wins = [t for t in trades if t.pnl > 0]
        losses = [t for t in trades if t.pnl <= 0]
        m.win_count = len(wins)
        m.loss_count = len(losses)
        m.win_rate_pct = (len(wins) / len(trades)) * 100 if trades else 0

        gross_profit = sum(t.pnl for t in wins)
        gross_loss = abs(sum(t.pnl for t in losses))
        m.profit_factor = gross_profit / gross_loss if gross_loss > 0 else float("inf")

        m.avg_win_pct = (
            np.mean([t.pnl_pct * 100 for t in wins]) if wins else 0.0
        )
        m.avg_loss_pct = (
            np.mean([t.pnl_pct * 100 for t in losses]) if losses else 0.0
        )

        avg_trade = sum(t.pnl for t in trades) / len(trades)
        avg_win = gross_profit / len(wins) if wins else 0
        avg_loss_val = -gross_loss / len(losses) if losses else 0
        m.expectancy = float(
            (m.win_rate_pct / 100) * avg_win
            - ((1 - m.win_rate_pct / 100)) * avg_loss_val
        )

        # Consecutive wins / losses
        consec_wins = 0
        consec_losses = 0
        m.max_consecutive_wins = 0
        m.max_consecutive_losses = 0
        for t in trades:
            if t.pnl > 0:
                consec_wins += 1
                consec_losses = 0
                m.max_consecutive_wins = max(m.max_consecutive_wins, consec_wins)
            else:
                consec_losses += 1
                consec_wins = 0
                m.max_consecutive_losses = max(m.max_consecutive_losses, consec_losses)

    # --- Monthly returns ---
    if len(result.timestamps) > 0:
        eq_series = pd.Series(result.equity_curve, index=pd.DatetimeIndex(result.timestamps))
        monthly = eq_series.resample("ME").last()
        monthly_returns = monthly.pct_change().dropna()
        m.monthly_returns = monthly_returns * 100  # as %

    return m


def print_metrics(m: MetricsResult) -> str:
    """Format metrics as a human-readable string."""
    lines = [
        "=" * 52,
        "  PERFORMANCE REPORT",
        "=" * 52,
        "",
        f"  Total Return:        {m.total_return_pct:>8.2f} %",
        f"  CAGR:                {m.cagr_pct:>8.2f} %",
        f"  Volatility (ann.):   {m.volatility_pct:>8.2f} %",
        f"  Sharpe Ratio:        {m.sharpe_ratio:>8.2f}",
        f"  Sortino Ratio:       {m.sortino_ratio:>8.2f}",
        f"  Calmar Ratio:        {m.calmar_ratio:>8.2f}",
        f"  Max Drawdown:        {m.max_drawdown_pct:>8.2f} %",
        f"  Max DD Duration:     {m.max_drawdown_duration_days:>4d} days",
        "",
        "-" * 52,
        "  TRADE STATISTICS",
        "-" * 52,
        "",
        f"  Total Trades:        {m.total_trades:>8d}",
        f"  Win / Loss:          {m.win_count:>4d} / {m.loss_count:<4d}",
        f"  Win Rate:            {m.win_rate_pct:>8.2f} %",
        f"  Profit Factor:       {m.profit_factor:>8.2f}",
        f"  Avg Win / Loss:      {m.avg_win_pct:>+6.2f} % / {m.avg_loss_pct:>+6.2f} %",
        f"  Expectancy:          {m.expectancy:>+8.2f}",
        f"  Max Consec Wins:     {m.max_consecutive_wins:>8d}",
        f"  Max Consec Losses:   {m.max_consecutive_losses:>8d}",
        "=" * 52,
    ]
    return "\n".join(lines)
