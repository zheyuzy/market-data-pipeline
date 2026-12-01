from __future__ import annotations

import logging
from datetime import datetime, timezone

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)


def clean_raw(raw: pd.DataFrame, ffill_limit: int = 5) -> pd.DataFrame:
    if raw.empty:
        return raw.copy()
    df = raw.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["ticker", "date"]).drop_duplicates(["ticker", "date"], keep="last")
    for c in ("open", "high", "low", "close", "adj_close", "volume", "dividends", "stock_splits"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["dividends"] = df["dividends"].fillna(0.0)
    df["stock_splits"] = df["stock_splits"].fillna(0.0)
    df["adj_close"] = df["adj_close"].fillna(df["close"])
    bad = (df[["open", "high", "low", "close"]] <= 0).any(axis=1) | (df["high"] < df["low"]) | df["close"].isna()
    if bad.any():
        log.warning("dropping %d invalid rows", int(bad.sum()))
        df = df[~bad]
    df = df.sort_values(["ticker", "date"])
    df[["open", "high", "low", "close", "adj_close"]] = df.groupby("ticker")[["open", "high", "low", "close", "adj_close"]].ffill(limit=ffill_limit)
    df["volume"] = df.groupby("ticker")["volume"].transform(lambda s: s.fillna(0))
    df["adj_factor"] = np.where(df["close"] > 0, df["adj_close"] / df["close"], 1.0)
    df["adj_open"] = df["open"] * df["adj_factor"]
    df["adj_high"] = df["high"] * df["adj_factor"]
    df["adj_low"] = df["low"] * df["adj_factor"]
    split = df["stock_splits"].replace(0, np.nan)
    cum_split = split.groupby(df["ticker"]).cumprod().fillna(1.0)
    df["adj_volume"] = df["volume"] * cum_split
    df["updated_at"] = datetime.now(timezone.utc).isoformat()
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    return df


def backfill_calendar(clean: pd.DataFrame) -> pd.DataFrame:
    if clean.empty:
        return clean
    frames = []
    for ticker, g in clean.groupby("ticker"):
        g = g.copy()
        g["date"] = pd.to_datetime(g["date"])
        idx = pd.bdate_range(g["date"].min(), g["date"].max())
        g = g.set_index("date").reindex(idx)
        g["ticker"] = ticker
        g[["open", "high", "low", "close", "adj_close", "adj_open", "adj_high", "adj_low"]] = g[["open", "high", "low", "close", "adj_close", "adj_open", "adj_high", "adj_low"]].ffill()
        g["volume"] = g["volume"].fillna(0)
        g["adj_volume"] = g["adj_volume"].fillna(0)
        g = g.reset_index().rename(columns={"index": "date"})
        g["date"] = g["date"].dt.strftime("%Y-%m-%d")
        frames.append(g)
    return pd.concat(frames, ignore_index=True).sort_values(["ticker", "date"])
