"""Port of the ChatGPT V5 trading bot strategy with proper bar-by-bar execution."""

from typing import List

import pandas as pd

from ..config import BacktestConfig
from ..core.engine import Signal, Trade, Side
from .base import BaseStrategy


class V5Strategy(BaseStrategy):
    """V5 strategy as a proper look-ahead-free bar-by-bar strategy.

    Signal logic (per-bar score):
      - SMA10 > SMA50 → +1, else -1
      - EMA10 > EMA50 → +1, else -1
      - MACD line > MACD signal → +1, else -1
      - RSI < 30 → +1, RSI > 70 → -1
      - Price < lower BB → +1, price > upper BB → -1
      - Volume ratio > 1.5 → +1

    Entry requires total score >= threshold (default 3.0).
    """

    def __init__(self, cfg: BacktestConfig):
        super().__init__()
        self.cfg = cfg

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def next(self, df: pd.DataFrame, i: int, open_trades: List[Trade]) -> List[Signal]:
        row = df.iloc[i]
        signals: list[Signal] = []

        # Only one open position at a time (V5 convention)
        if any(t.side == Side.LONG for t in open_trades):
            return signals

        score = self._compute_score(row)

        if score >= self._entry_threshold():
            size = self._position_size(row)
            if size > 0:
                signals.append(Signal(
                    side=Side.LONG,
                    size=size,
                    stop_loss=row["close"] * (1 - self.cfg.stop_loss_pct),
                    take_profit=row["close"] * (1 + self.cfg.take_profit_pct),
                    trailing_activation=row["close"] * (1 + self.cfg.trailing_stop_activates_pct),
                    trailing_distance=self.cfg.trailing_stop_distance_pct,
                    metadata={"score": score},
                ))
        elif score <= -self._entry_threshold():
            size = self._position_size(row)
            if size > 0:
                signals.append(Signal(
                    side=Side.SHORT,
                    size=size,
                    stop_loss=row["close"] * (1 + self.cfg.stop_loss_pct),
                    take_profit=row["close"] * (1 - self.cfg.take_profit_pct),
                    trailing_activation=row["close"] * (1 - self.cfg.trailing_stop_activates_pct),
                    trailing_distance=self.cfg.trailing_stop_distance_pct,
                    metadata={"score": score},
                ))

        return signals

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _compute_score(self, row: pd.Series) -> float:
        score = 0.0

        # SMA crossover
        if row.get("sma10") and row.get("sma50"):
            score += self.cfg.weight_sma * (1.0 if row["sma10"] > row["sma50"] else -1.0)

        # EMA crossover
        if row.get("ema10") and row.get("ema50"):
            score += self.cfg.weight_ema * (1.0 if row["ema10"] > row["ema50"] else -1.0)

        # MACD
        if row.get("macd_line") is not None and row.get("macd_signal") is not None:
            score += self.cfg.weight_macd * (1.0 if row["macd_line"] > row["macd_signal"] else -1.0)

        # RSI
        rsi = row.get("rsi")
        if rsi is not None:
            if rsi < self.cfg.rsi_oversold:
                score += self.cfg.weight_rsi
            elif rsi > self.cfg.rsi_overbought:
                score -= self.cfg.weight_rsi

        # Bollinger
        close = row.get("close")
        bb_lower = row.get("bb_lower")
        bb_upper = row.get("bb_upper")
        if close is not None and bb_lower is not None and bb_upper is not None:
            if close < bb_lower:
                score += self.cfg.weight_bb
            elif close > bb_upper:
                score -= self.cfg.weight_bb

        # Relative volume
        vr = row.get("volume_ratio")
        if vr is not None and vr > self.cfg.volume_ratio_threshold:
            score += self.cfg.weight_volume

        # Gap (overnight move)
        gap = row.get("gap_pct")
        if gap is not None:
            if abs(gap) > 0.5:  # gap > 0.5 %
                if gap > 0:
                    score += self.cfg.weight_gap * 0.5
                else:
                    score -= self.cfg.weight_gap * 0.5

        return score

    def _entry_threshold(self) -> float:
        """Minimum absolute score to enter a trade."""
        total_weight = (
            self.cfg.weight_sma * 2
            + self.cfg.weight_ema * 2
            + self.cfg.weight_macd * 2
            + self.cfg.weight_rsi
            + self.cfg.weight_bb
            + self.cfg.weight_volume
        )
        return total_weight * 0.35  # 35 % of max possible score

    def _position_size(self, row: pd.Series) -> int:
        """ATR-based position sizing matching V5 logic."""
        capital = self.cfg.initial_capital
        price = row["close"]
        atr = row.get("atr")
        if atr is None or atr <= 0 or price <= 0:
            return 0

        risk_amount = capital * self.cfg.risk_per_trade_pct
        atr_size = int(risk_amount / atr)
        capital_size = int(capital / price)
        return max(1, min(atr_size, capital_size))
