"""Data fetching and indicator computation."""

from datetime import datetime
from typing import Optional

import numpy as np
import pandas as pd
import yfinance as yf

from ..config import BacktestConfig


def download_data(symbol: str, cfg: BacktestConfig) -> pd.DataFrame:
    """Download daily OHLCV data via yfinance and compute all indicators."""
    end = cfg.data_end or datetime.today().strftime("%Y-%m-%d")
    df = yf.download(symbol, start=cfg.data_start, end=end, auto_adjust=True, progress=False)
    if df.empty:
        raise ValueError(f"No data for {symbol} from {cfg.data_start} to {end}")

    # Flatten MultiIndex columns if present (yfinance returns them for multi-ticker)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df.columns = [c.lower() for c in df.columns]
    df = df.rename(columns={
        "open": "open", "high": "high", "low": "low",
        "close": "close", "volume": "volume",
    })
    df.sort_index(inplace=True)
    compute_indicators(df, cfg)
    return df


def compute_indicators(df: pd.DataFrame, cfg: BacktestConfig) -> None:
    """Compute all technical indicators in-place on *df*."""
    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]

    # --- Moving averages ---
    df["sma10"] = close.rolling(cfg.sma_fast).mean()
    df["sma50"] = close.rolling(cfg.sma_slow).mean()
    df["ema10"] = close.ewm(span=cfg.ema_fast, adjust=False).mean()
    df["ema50"] = close.ewm(span=cfg.ema_slow, adjust=False).mean()

    # --- MACD ---
    ema_fast = close.ewm(span=cfg.macd_fast, adjust=False).mean()
    ema_slow = close.ewm(span=cfg.macd_slow, adjust=False).mean()
    df["macd_line"] = ema_fast - ema_slow
    df["macd_signal"] = df["macd_line"].ewm(span=cfg.macd_signal, adjust=False).mean()
    df["macd_hist"] = df["macd_line"] - df["macd_signal"]

    # --- RSI ---
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(cfg.rsi_period).mean()
    avg_loss = loss.rolling(cfg.rsi_period).mean()
    # Wilder smoothing after first value
    avg_gain.iloc[cfg.rsi_period:] = gain.iloc[cfg.rsi_period:].ewm(
        span=cfg.rsi_period, adjust=False
    ).mean().iloc[cfg.rsi_period:]
    avg_loss.iloc[cfg.rsi_period:] = loss.iloc[cfg.rsi_period:].ewm(
        span=cfg.rsi_period, adjust=False
    ).mean().iloc[cfg.rsi_period:]
    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["rsi"] = 100 - (100 / (1 + rs))

    # --- Bollinger Bands ---
    bb_mid = close.rolling(cfg.bb_period).mean()
    bb_std = close.rolling(cfg.bb_period).std(ddof=0)
    df["bb_mid"] = bb_mid
    df["bb_upper"] = bb_mid + cfg.bb_std * bb_std
    df["bb_lower"] = bb_mid - cfg.bb_std * bb_std
    df["bb_width"] = (df["bb_upper"] - df["bb_lower"]) / bb_mid

    # --- ATR ---
    prev_close = close.shift(1)
    tr = pd.concat([
        high - low,
        (high - prev_close).abs(),
        (low - prev_close).abs(),
    ], axis=1).max(axis=1)
    df["atr"] = tr.ewm(span=cfg.atr_period, adjust=False).mean()

    # --- Volume ---
    df["volume_ma"] = volume.rolling(cfg.volume_ma_period).mean()
    df["volume_ratio"] = volume / df["volume_ma"].replace(0, np.nan)

    # --- Gap (overnight return) ---
    df["gap_pct"] = (df["open"] / prev_close - 1) * 100

    # --- Price changes ---
    df["return"] = close.pct_change()
    df["high_return"] = high / prev_close - 1
    df["low_return"] = low / prev_close - 1

    # Drop rows that can't have indicators yet
    min_period = max(cfg.sma_slow, cfg.bb_period, cfg.rsi_period) + 1
    df.dropna(inplace=True, how="any", subset=["sma50", "bb_mid", "rsi"])


def resample_to_bars(df: pd.DataFrame, freq: str = "D") -> pd.DataFrame:
    """Resample intraday data to a lower frequency (e.g. 'W', 'M')."""
    ohlc = {
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum",
    }
    return df.resample(freq).agg(ohlc).dropna()
