import sqlite3

import numpy as np
import pandas as pd
import pytest

from btc_sidekick.deribit import parse_instrument_name
from btc_sidekick.pipeline import btc_microstructure, snapshot_option_chain, store_ohlcv


def test_parse_instrument_name():
    meta = parse_instrument_name("BTC-27DEC24-100000-C")
    assert meta["currency"] == "BTC"
    assert meta["strike"] == 100000.0
    assert meta["option_type"] == "call"
    assert meta["expiry"].year == 2024 and meta["expiry"].month == 12 and meta["expiry"].day == 27
    put = parse_instrument_name("BTC-31JAN25-80000-P")
    assert put["option_type"] == "put"
    with pytest.raises(ValueError):
        parse_instrument_name("BTC-PERPETUAL")


def _fake_chain():
    return pd.DataFrame([
        {"instrument_name": "BTC-27DEC24-100000-C", "expiry": pd.Timestamp("2024-12-27", tz="UTC"),
         "strike": 100000.0, "option_type": "call", "mark_iv": 55.0, "underlying_price": 97000.0,
         "bid_price": 0.05, "ask_price": 0.055, "mark_price": 0.052, "open_interest": 120.0, "volume": 10.0},
        {"instrument_name": "BTC-27DEC24-100000-P", "expiry": pd.Timestamp("2024-12-27", tz="UTC"),
         "strike": 100000.0, "option_type": "put", "mark_iv": 58.0, "underlying_price": 97000.0,
         "bid_price": 0.06, "ask_price": 0.066, "mark_price": 0.063, "open_interest": 90.0, "volume": 8.0},
    ])


def test_snapshot_option_chain_writes_rows():
    conn = sqlite3.connect(":memory:")
    n = snapshot_option_chain(conn, chain=_fake_chain())
    assert n == 2
    stored = pd.read_sql("SELECT * FROM btc_option_chain", conn)
    assert len(stored) == 2
    assert set(stored["option_type"]) == {"call", "put"}


def test_store_ohlcv_and_microstructure():
    dates = pd.date_range("2024-01-01", periods=90, freq="D", tz="UTC")
    close = 40000 * np.exp(np.cumsum(np.random.default_rng(0).normal(0, 0.02, 90)))
    ohlcv = pd.DataFrame({
        "timestamp": dates, "open": close, "high": close * 1.02,
        "low": close * 0.98, "close": close, "volume": 1000.0,
    })
    conn = sqlite3.connect(":memory:")
    assert store_ohlcv(conn, ohlcv=ohlcv) == 90
    out = btc_microstructure(ohlcv)
    assert {"cs_spread", "kyle_lambda", "simple_return"} <= set(out.columns)
    assert out["cs_spread"].dropna().ge(0).all()
