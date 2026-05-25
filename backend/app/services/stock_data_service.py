"""
Stock data fetching service.
Primary: yfinance (free, no API key required)
Fallback: Alpha Vantage (paid/free tier, requires API key in config)
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, Tuple

import yfinance as yf
import pandas as pd
import numpy as np

from ..config import ALPHA_VANTAGE_API_KEY

logger = logging.getLogger(__name__)


def _to_yfinance_code(stock_code: str, market: str) -> str:
    """Convert user input to yfinance ticker format."""
    code = stock_code.strip().upper()
    if market == "us":
        return code  # AAPL, MSFT, etc.
    elif market == "cn":
        # Detect exchange: 6xxxxx = Shanghai, 0xxxxx/3xxxxx = Shenzhen
        if code.endswith(".SS") or code.endswith(".SZ"):
            return code
        if code.startswith("6"):
            return f"{code}.SS"
        else:
            return f"{code}.SZ"
    return code


def _calculate_rsi(series: pd.Series, period: int = 14) -> float:
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = (-delta.where(delta < 0, 0.0))
    avg_gain = gain.rolling(window=period, min_periods=period).mean()
    avg_loss = loss.rolling(window=period, min_periods=period).mean()
    # Use Wilder's smoothing
    for i in range(period, len(avg_gain)):
        avg_gain.iloc[i] = (avg_gain.iloc[i - 1] * (period - 1) + gain.iloc[i]) / period
        avg_loss.iloc[i] = (avg_loss.iloc[i - 1] * (period - 1) + loss.iloc[i]) / period
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return round(rsi.iloc[-1], 2) if not pd.isna(rsi.iloc[-1]) else 50.0


def _calculate_macd(series: pd.Series) -> Tuple[float, float, float]:
    ema12 = series.ewm(span=12).mean()
    ema26 = series.ewm(span=26).mean()
    dif = ema12 - ema26
    dea = dif.ewm(span=9).mean()
    macd_bar = (dif - dea) * 2
    return round(dif.iloc[-1], 4), round(dea.iloc[-1], 4), round(macd_bar.iloc[-1], 4)


def _calculate_bollinger(series: pd.Series, period: int = 20) -> Tuple[float, float, float]:
    ma = series.rolling(window=period).mean()
    std = series.rolling(window=period).std()
    upper = ma + 2 * std
    lower = ma - 2 * std
    return round(upper.iloc[-1], 2), round(ma.iloc[-1], 2), round(lower.iloc[-1], 2)


def get_stock_data_yfinance(stock_code: str, market: str) -> Optional[dict]:
    """Fetch stock data using yfinance (free, primary source)."""
    try:
        ticker_str = _to_yfinance_code(stock_code, market)
        logger.info(f"Fetching yfinance data for {ticker_str}")
        ticker = yf.Ticker(ticker_str)

        # Get historical data (last 60 trading days for indicators)
        hist = ticker.history(period="3mo")
        if hist.empty or len(hist) < 20:
            logger.warning(f"No historical data for {ticker_str}")
            return None

        close = hist["Close"]
        high = hist["High"]
        low = hist["Low"]
        volume = hist["Volume"]

        current_price = round(close.iloc[-1], 2)
        prev_close = round(close.iloc[-2], 2) if len(close) > 1 else current_price
        change = round(current_price - prev_close, 2)
        change_pct = round((change / prev_close) * 100, 2) if prev_close else 0

        # Moving averages
        ma5 = round(close.rolling(5).mean().iloc[-1], 2) if len(close) >= 5 else None
        ma20 = round(close.rolling(20).mean().iloc[-1], 2) if len(close) >= 20 else None
        ma60 = round(close.rolling(60).mean().iloc[-1], 2) if len(close) >= 60 else None

        # Technical indicators
        rsi = _calculate_rsi(close)
        macd_dif, macd_dea, macd_bar = _calculate_macd(close)
        bb_upper, bb_mid, bb_lower = _calculate_bollinger(close)

        # Volume analysis
        avg_volume = round(volume.tail(20).mean(), 0)
        latest_volume = round(volume.iloc[-1], 0)
        volume_ratio = round(latest_volume / avg_volume, 2) if avg_volume > 0 else 1.0

        # 52-week high/low
        year_high = round(high.tail(252).max(), 2) if len(high) >= 252 else round(high.max(), 2)
        year_low = round(low.tail(252).min(), 2) if len(low) >= 252 else round(low.min(), 2)

        # Info
        info = {}
        try:
            info = ticker.info or {}
        except Exception:
            pass

        return {
            "ticker": ticker_str,
            "market": market,
            "current_price": current_price,
            "change": change,
            "change_pct": change_pct,
            "high_day": round(high.iloc[-1], 2),
            "low_day": round(low.iloc[-1], 2),
            "volume": int(latest_volume),
            "avg_volume": int(avg_volume),
            "volume_ratio": volume_ratio,
            "ma5": ma5,
            "ma20": ma20,
            "ma60": ma60,
            "rsi_14": rsi,
            "macd_dif": macd_dif,
            "macd_dea": macd_dea,
            "macd_bar": macd_bar,
            "bb_upper": bb_upper,
            "bb_mid": bb_mid,
            "bb_lower": bb_lower,
            "year_high": year_high,
            "year_low": year_low,
            "company_name": info.get("longName") or info.get("shortName") or stock_code,
            "sector": info.get("sector", "N/A"),
            "industry": info.get("industry", "N/A"),
            "market_cap": info.get("marketCap"),
            "pe_ratio": info.get("trailingPE"),
            "eps": info.get("trailingEps"),
            "dividend_yield": info.get("dividendYield"),
            "52w_high": info.get("fiftyTwoWeekHigh", year_high),
            "52w_low": info.get("fiftyTwoWeekLow", year_low),
            "source": "yfinance",
        }
    except Exception as e:
        logger.error(f"yfinance error for {stock_code}: {e}")
        return None


def get_stock_data_alphavantage(stock_code: str, market: str) -> Optional[dict]:
    """Fetch stock data using Alpha Vantage API (paid/free fallback)."""
    if not ALPHA_VANTAGE_API_KEY:
        logger.warning("Alpha Vantage API key not configured")
        return None

    try:
        import httpx

        symbol = stock_code.strip().upper()
        url = (
            f"https://www.alphavantage.co/query"
            f"?function=TIME_SERIES_DAILY"
            f"&symbol={symbol}"
            f"&outputsize=compact"
            f"&apikey={ALPHA_VANTAGE_API_KEY}"
        )

        response = httpx.get(url, timeout=30)
        data = response.json()

        if "Time Series (Daily)" not in data:
            logger.warning(f"Alpha Vantage no data for {symbol}: {data.get('Note', '')}")
            return None

        ts = data["Time Series (Daily)"]
        dates = sorted(ts.keys(), reverse=True)

        if len(dates) < 2:
            return None

        latest = ts[dates[0]]
        prev = ts[dates[1]]

        current_price = round(float(latest["4. close"]), 2)
        prev_close = round(float(prev["4. close"]), 2)
        change = round(current_price - prev_close, 2)
        change_pct = round((change / prev_close) * 100, 2)

        # Build price series for indicators
        closes = []
        for d in dates[:60]:
            closes.append(float(ts[d]["4. close"]))
        closes.reverse()
        series = pd.Series(closes)

        rsi = _calculate_rsi(series)
        ma5 = round(series.tail(5).mean(), 2) if len(series) >= 5 else None
        ma20 = round(series.tail(20).mean(), 2) if len(series) >= 20 else None

        return {
            "ticker": symbol,
            "market": market,
            "current_price": current_price,
            "change": change,
            "change_pct": change_pct,
            "high_day": round(float(latest["2. high"]), 2),
            "low_day": round(float(latest["3. low"]), 2),
            "volume": int(float(latest["5. volume"])),
            "source": "alphavantage",
            "ma5": ma5,
            "ma20": ma20,
            "rsi_14": rsi,
        }
    except Exception as e:
        logger.error(f"Alpha Vantage error for {stock_code}: {e}")
        return None


def get_stock_data(stock_code: str, stock_name: str, market: str = "cn") -> dict:
    """
    Fetch stock data: yfinance primary, Alpha Vantage fallback.
    Returns a dict with data or empty dict if both fail.
    """
    data = get_stock_data_yfinance(stock_code, market)
    if data:
        return data

    logger.info(f"yfinance failed for {stock_code}, trying Alpha Vantage fallback")
    data = get_stock_data_alphavantage(stock_code, market)
    if data:
        return data

    logger.warning(f"All data sources failed for {stock_code}")
    return {}


def format_stock_data_for_prompt(stock_data: dict) -> str:
    """Format stock data into a readable string for LLM prompts."""
    if not stock_data:
        return "（无法获取实时数据，请基于股票名称和代码进行通用分析）"

    market_label = "美股" if stock_data.get("market") == "us" else "A股"
    lines = [
        f"【实时行情数据 - {market_label}】",
        f"股票: {stock_data.get('company_name', '')} ({stock_data.get('ticker', '')})",
        f"最新价: ${stock_data['current_price']:.2f}" if stock_data.get("market") == "us"
        else f"最新价: ¥{stock_data['current_price']:.2f}",
    ]

    if "change" in stock_data:
        arrow = "📈" if stock_data.get("change", 0) >= 0 else "📉"
        lines.append(f"涨跌: {arrow} {stock_data['change']:+.2f} ({stock_data['change_pct']:+.2f}%)")

    lines.extend([
        f"今日高/低: {stock_data.get('high_day', 'N/A')} / {stock_data.get('low_day', 'N/A')}",
        f"成交量: {stock_data.get('volume', 'N/A'):,}",
    ])

    if stock_data.get("ma5"):
        price = stock_data["current_price"]
        ma5 = stock_data["ma5"]
        trend_5 = "↑ 价格在MA5上方" if price > ma5 else "↓ 价格在MA5下方"
        lines.append(f"MA5: {ma5:.2f} ({trend_5})")

    if stock_data.get("ma20"):
        ma20 = stock_data["ma20"]
        trend_20 = "↑ 价格在MA20上方" if stock_data["current_price"] > ma20 else "↓ 价格在MA20下方"
        lines.append(f"MA20: {ma20:.2f} ({trend_20})")

    if stock_data.get("rsi_14"):
        rsi = stock_data["rsi_14"]
        if rsi >= 70:
            rsi_note = "超买区域 ⚠️"
        elif rsi <= 30:
            rsi_note = "超卖区域 💡"
        else:
            rsi_note = "中性区域"
        lines.append(f"RSI(14): {rsi:.1f} ({rsi_note})")

    if stock_data.get("macd_dif") is not None:
        macd_line = f"MACD: DIF={stock_data['macd_dif']:.3f}, DEA={stock_data['macd_dea']:.3f}, BAR={stock_data['macd_bar']:.3f}"
        if stock_data["macd_bar"] > 0:
            macd_line += " (多头动能)"
        else:
            macd_line += " (空头动能)"
        lines.append(macd_line)

    if stock_data.get("bb_upper"):
        bb = f"BOLL上/中/下: {stock_data['bb_upper']:.2f} / {stock_data['bb_mid']:.2f} / {stock_data['bb_lower']:.2f}"
        price = stock_data["current_price"]
        if price >= stock_data["bb_upper"]:
            bb += " (价格触及上轨)"
        elif price <= stock_data["bb_lower"]:
            bb += " (价格触及下轨)"
        else:
            bb += " (价格在轨道内)"
        lines.append(bb)

    if stock_data.get("pe_ratio"):
        lines.append(f"市盈率(PE): {stock_data['pe_ratio']:.2f}")
    if stock_data.get("market_cap"):
        cap = stock_data["market_cap"]
        if cap > 1e12:
            cap_str = f"${cap/1e12:.2f}T"
        elif cap > 1e9:
            cap_str = f"${cap/1e9:.2f}B"
        else:
            cap_str = f"${cap/1e6:.2f}M"
        lines.append(f"市值: {cap_str}")

    lines.append(f"52周高/低: {stock_data.get('52w_high', 'N/A')} / {stock_data.get('52w_low', 'N/A')}")
    lines.append(f"数据来源: {stock_data.get('source', 'N/A')}")

    return "\n".join(lines)
