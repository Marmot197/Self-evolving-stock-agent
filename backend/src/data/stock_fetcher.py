"""Date-gated stock data fetcher for KR and US markets.

fetch(ticker, end_date) NEVER returns data after end_date.
This enforces look-ahead bias prevention in training mode.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

import pandas as pd
import pandas_ta as ta


_KR_PATTERN = re.compile(r"^\d{6}$")


def _is_korean(ticker: str) -> bool:
    """True if ticker looks like a KRX 6-digit code."""
    clean = ticker.replace(".KS", "").replace(".KQ", "")
    return bool(_KR_PATTERN.match(clean))


def fetch(ticker: str, end_date: date, lookback_days: int = 180) -> pd.DataFrame:
    """
    Fetch OHLCV + technical indicators for *ticker* up to *end_date* (inclusive).
    Returns empty DataFrame on failure (caller should skip the prediction).

    Columns: open, high, low, close, volume, sma20, sma50, rsi14, macd, macd_signal
    """
    start_date = end_date - timedelta(days=lookback_days)

    try:
        if _is_korean(ticker):
            df = _fetch_kr(ticker, start_date, end_date)
        else:
            df = _fetch_us(ticker, start_date, end_date)
    except Exception as exc:
        print(f"[stock_fetcher] Failed to fetch {ticker}: {exc}")
        return pd.DataFrame()

    if df.empty:
        return df

    # Enforce date gate — belt-and-suspenders
    df = df[df.index.date <= end_date]  # type: ignore[union-attr]

    # Add technical indicators
    df = _add_indicators(df)
    return df.dropna(subset=["close"])


def _fetch_us(ticker: str, start: date, end: date) -> pd.DataFrame:
    import yfinance as yf

    raw = yf.download(ticker, start=start, end=end + timedelta(days=1),
                      progress=False, auto_adjust=True)
    if raw.empty:
        return pd.DataFrame()
    raw.columns = [c.lower() for c in raw.columns]
    return raw[["open", "high", "low", "close", "volume"]]


def _fetch_kr(ticker: str, start: date, end: date) -> pd.DataFrame:
    try:
        import FinanceDataReader as fdr
        code = ticker.replace(".KS", "").replace(".KQ", "")
        raw = fdr.DataReader(code, start=start.strftime("%Y-%m-%d"),
                             end=end.strftime("%Y-%m-%d"))
        raw.columns = [c.lower() for c in raw.columns]
        for col in ["open", "high", "low", "close", "volume"]:
            if col not in raw.columns:
                return pd.DataFrame()
        return raw[["open", "high", "low", "close", "volume"]]
    except Exception:
        # Fallback: try yfinance with .KS suffix
        import yfinance as yf
        from datetime import timedelta
        suffix = ".KS" if not ticker.endswith((".KS", ".KQ")) else ""
        raw = yf.download(ticker + suffix, start=start,
                          end=end + timedelta(days=1), progress=False,
                          auto_adjust=True)
        if raw.empty:
            return pd.DataFrame()
        raw.columns = [c.lower() for c in raw.columns]
        return raw[["open", "high", "low", "close", "volume"]]


def _add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["sma20"] = ta.sma(df["close"], length=20)
    df["sma50"] = ta.sma(df["close"], length=50)
    df["rsi14"] = ta.rsi(df["close"], length=14)
    macd_df = ta.macd(df["close"])
    if macd_df is not None and not macd_df.empty:
        df["macd"] = macd_df.iloc[:, 0]
        df["macd_signal"] = macd_df.iloc[:, 1]
    else:
        df["macd"] = float("nan")
        df["macd_signal"] = float("nan")
    return df
