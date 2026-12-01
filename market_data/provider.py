from __future__ import annotations

import logging
from datetime import date, datetime, timezone

import pandas as pd
import yfinance as yf

log = logging.getLogger(__name__)


def _normalize(df: pd.DataFrame, ticker: str, ingested_at: str) -> pd.DataFrame:
    cols = ["ticker", "date", "open", "high", "low", "close", "adj_close", "volume", "dividends", "stock_splits", "ingested_at"]
    if df is None or df.empty:
        return pd.DataFrame(columns=cols)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    out = df.rename(columns={"Open": "open", "High": "high", "Low": "low", "Close": "close", "Adj Close": "adj_close", "Volume": "volume", "Dividends": "dividends", "Stock Splits": "stock_splits"}).copy()
    out.index = pd.to_datetime(out.index)
    out = out.reset_index().rename(columns={"Date": "date", "Datetime": "date"})
    out["date"] = pd.to_datetime(out["date"]).dt.strftime("%Y-%m-%d")
    out["ticker"] = ticker
    out["ingested_at"] = ingested_at
    for c in ("open", "high", "low", "close", "adj_close", "volume"):
        if c not in out:
            out[c] = pd.NA
    for c in ("dividends", "stock_splits"):
        if c not in out:
            out[c] = 0.0
    return out[cols]


def fetch_ticker(ticker: str, start: date, end: date) -> pd.DataFrame:
    ingested_at = datetime.now(timezone.utc).isoformat()
    hist = yf.Ticker(ticker).history(start=start.isoformat(), end=end.isoformat(), auto_adjust=False, actions=True, repair=True)
    return _normalize(hist, ticker, ingested_at)


def fetch_many(tickers: list[str], start: date, end: date) -> pd.DataFrame:
    frames = []
    for tk in tickers:
        try:
            df = fetch_ticker(tk, start, end)
        except Exception as e:
            log.warning("fetch failed for %s: %s", tk, e)
            continue
        if not df.empty:
            frames.append(df)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)
