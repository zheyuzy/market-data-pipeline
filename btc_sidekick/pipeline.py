from __future__ import annotations

import sqlite3

import pandas as pd

from .deribit import get_ohlcv, get_option_chain


def snapshot_option_chain(conn: sqlite3.Connection, currency="BTC", chain=None):
    if chain is None:
        chain = get_option_chain(currency)
    if chain.empty:
        return 0
    out = chain.copy()
    out["expiry"] = pd.to_datetime(out["expiry"]).dt.strftime("%Y-%m-%d")
    out["snapshot_ts"] = pd.Timestamp.now(tz="UTC").isoformat()
    out.to_sql("btc_option_chain", conn, if_exists="append", index=False)
    return len(out)


def store_ohlcv(conn: sqlite3.Connection, instrument_name="BTC-PERPETUAL", resolution=1440, ohlcv=None):
    if ohlcv is None:
        ohlcv = get_ohlcv(instrument_name, resolution)
    if ohlcv.empty:
        return 0
    out = ohlcv.copy()
    out["instrument_name"] = instrument_name
    out["timestamp"] = pd.to_datetime(out["timestamp"]).dt.strftime("%Y-%m-%dT%H:%M:%S")
    out.to_sql("btc_ohlcv", conn, if_exists="append", index=False)
    return len(out)


def btc_microstructure(ohlcv: pd.DataFrame) -> pd.DataFrame:
    from market_data.microstructure import corwin_schultz_spread, kyle_lambda

    df = ohlcv.sort_values("timestamp").reset_index(drop=True).copy()
    df["cs_spread"] = corwin_schultz_spread(df["high"], df["low"]).values
    df["kyle_lambda"] = kyle_lambda(df["close"], df["volume"]).values
    df["simple_return"] = df["close"].pct_change()
    return df
