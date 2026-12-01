from __future__ import annotations

import numpy as np
import pandas as pd

from market_data.clean import clean_raw
from market_data.db import get_conn, init_db, load_clean, upsert_clean, upsert_raw
from market_data.features import add_features


def make_raw(n=80, ticker="TEST"):
    dates = pd.bdate_range("2024-01-02", periods=n)
    close = 100 * np.exp(np.cumsum(np.random.default_rng(0).normal(0, 0.01, n)))
    return pd.DataFrame({
        "ticker": ticker,
        "date": dates.strftime("%Y-%m-%d"),
        "open": close,
        "high": close * 1.01,
        "low": close * 0.99,
        "close": close,
        "adj_close": close,
        "volume": 1_000_000,
        "dividends": 0.0,
        "stock_splits": 0.0,
        "ingested_at": "2024-01-01T00:00:00Z",
    })


def test_clean_handles_duplicates_and_invalid():
    raw = make_raw(20)
    raw.loc[3, "close"] = -1
    dup = pd.concat([raw, raw.iloc[[0]]], ignore_index=True)
    clean = clean_raw(dup)
    assert not clean.duplicated(["ticker", "date"]).any()
    assert (clean["close"] > 0).all()


def test_adjustment_factor_from_split():
    raw = make_raw(30)
    raw.loc[15:, "close"] = raw.loc[15:, "close"] / 2
    raw.loc[15, "stock_splits"] = 2.0
    clean = clean_raw(raw)
    assert np.allclose(clean["adj_open"], clean["open"] * clean["adj_factor"])


def test_features_returns_and_vol():
    clean = add_features(clean_raw(make_raw(100)))
    assert "log_return" in clean and "vol_21d" in clean
    assert pd.isna(clean["log_return"].iloc[0])
    assert clean["vol_21d"].dropna().gt(0).all()


def test_db_roundtrip(tmp_path):
    db = tmp_path / "t.db"
    init_db(db)
    raw = make_raw(40)
    clean = add_features(clean_raw(raw))
    with get_conn(db) as conn:
        assert upsert_raw(conn, raw) == 40
        assert upsert_clean(conn, clean) == len(clean)
        loaded = load_clean(conn, ["TEST"])
    assert len(loaded) == len(clean)
    assert loaded["ticker"].unique().tolist() == ["TEST"]
