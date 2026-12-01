from __future__ import annotations

import logging
from datetime import date, datetime, timezone

import pandas as pd

from .alpaca_client import get_bars

log = logging.getLogger(__name__)

COLS = ["ticker", "date", "open", "high", "low", "close", "adj_close", "volume", "dividends", "stock_splits", "ingested_at"]


def fetch_ticker(ticker: str, start: date, end: date) -> pd.DataFrame:
    ingested_at = datetime.now(timezone.utc).isoformat()
    raw = get_bars(ticker, start.isoformat(), end.isoformat(), adjustment="raw")
    adj = get_bars(ticker, start.isoformat(), end.isoformat(), adjustment="all")
    if raw.empty:
        return pd.DataFrame(columns=COLS)
    out = raw.rename(columns={"symbol": "ticker"}).copy()
    adj_close = adj.set_index("timestamp")["close"].rename("adj_close")
    out = out.set_index("timestamp").join(adj_close).reset_index()
    out["date"] = pd.to_datetime(out["timestamp"]).dt.strftime("%Y-%m-%d")
    out["dividends"] = 0.0
    out["stock_splits"] = 0.0
    out["ingested_at"] = ingested_at
    out["adj_close"] = out["adj_close"].fillna(out["close"])
    return out[COLS]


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
