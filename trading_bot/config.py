"""Global configuration for the trading bot backtesting system."""

from dataclasses import dataclass, field
from typing import List


@dataclass
class BacktestConfig:
    """Top-level backtest configuration."""

    # --- Capital & costs ---
    initial_capital: float = 100_000.0
    commission_pct: float = 0.001  # 0.1 % per trade
    slippage_pct: float = 0.001  # 0.1 % slippage per fill

    # --- Risk per trade (V5 defaults) ---
    risk_per_trade_pct: float = 0.01  # 1 % of capital per trade
    atr_period: int = 14

    # --- Stop / target ---
    stop_loss_pct: float = 0.03  # 3 % below entry
    take_profit_pct: float = 0.06  # 6 % above entry
    trailing_stop_activates_pct: float = 0.03  # trail activates at +3 % profit
    trailing_stop_distance_pct: float = 0.05  # 5 % trail from peak

    # --- Indicators ---
    sma_fast: int = 10
    sma_slow: int = 50
    ema_fast: int = 10
    ema_slow: int = 50
    rsi_period: int = 14
    rsi_oversold: float = 30.0
    rsi_overbought: float = 70.0
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9
    bb_period: int = 20
    bb_std: float = 2.0
    volume_ma_period: int = 20
    volume_ratio_threshold: float = 1.5  # relative volume > 1.5x average

    # --- Signal weights (V5-style scoring) ---
    weight_sma: float = 1.0
    weight_ema: float = 1.0
    weight_macd: float = 1.5
    weight_rsi: float = 1.0
    weight_bb: float = 0.5
    weight_volume: float = 0.5
    weight_gap: float = 0.5

    # --- Walk-forward ---
    wf_train_years: int = 2
    wf_test_years: int = 1
    wf_min_train_bars: int = 252

    # --- Symbols ---
    symbols: List[str] = field(default_factory=lambda: [
        "SPY", "QQQ", "AAPL", "MSFT", "GOOGL",
        "AMZN", "NVDA", "TSLA", "META", "JPM",
    ])

    # --- Data ---
    data_start: str = "2015-01-01"
    data_end: str = ""  # empty = today

    # --- Plotting ---
    plot_equity: bool = True
    plot_drawdown: bool = True
    plot_monthly_returns: bool = True
