from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import pandas as pd

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema.sql"


def connect(db_path: str | Path) -> sqlite3.Connection:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


@contextmanager
def get_conn(db_path: str | Path) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | Path, schema_path: Path = SCHEMA_PATH) -> None:
    schema = schema_path.read_text(encoding="utf-8")
    with get_conn(db_path) as conn:
        conn.executescript(schema)


def upsert_raw(conn: sqlite3.Connection, df: pd.DataFrame) -> int:
    if df.empty:
        return 0
    cols = ["ticker", "date", "open", "high", "low", "close", "adj_close", "volume", "dividends", "stock_splits", "ingested_at"]
    df = df.reindex(columns=cols)
    sql = f"""INSERT INTO raw_prices ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})
    ON CONFLICT(ticker, date) DO UPDATE SET open=excluded.open, high=excluded.high, low=excluded.low,
    close=excluded.close, adj_close=excluded.adj_close, volume=excluded.volume,
    dividends=excluded.dividends, stock_splits=excluded.stock_splits, ingested_at=excluded.ingested_at"""
    rows = df.where(pd.notnull(df), None).itertuples(index=False, name=None)
    conn.executemany(sql, list(rows))
    return len(df)


def upsert_clean(conn: sqlite3.Connection, df: pd.DataFrame) -> int:
    if df.empty:
        return 0
    cols = ["ticker", "date", "open", "high", "low", "close", "adj_close", "volume", "adj_factor", "adj_open", "adj_high", "adj_low", "adj_volume", "log_return", "simple_return", "vol_21d", "vol_63d", "updated_at"]
    df = df.reindex(columns=cols)
    sql = f"""INSERT INTO clean_prices ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})
    ON CONFLICT(ticker, date) DO UPDATE SET open=excluded.open, high=excluded.high, low=excluded.low,
    close=excluded.close, adj_close=excluded.adj_close, volume=excluded.volume, adj_factor=excluded.adj_factor,
    adj_open=excluded.adj_open, adj_high=excluded.adj_high, adj_low=excluded.adj_low, adj_volume=excluded.adj_volume,
    log_return=excluded.log_return, simple_return=excluded.simple_return, vol_21d=excluded.vol_21d,
    vol_63d=excluded.vol_63d, updated_at=excluded.updated_at"""
    rows = df.where(pd.notnull(df), None).itertuples(index=False, name=None)
    conn.executemany(sql, list(rows))
    return len(df)


def load_raw(conn: sqlite3.Connection, tickers: list[str] | None = None, start: str | None = None, end: str | None = None) -> pd.DataFrame:
    q = "SELECT * FROM raw_prices WHERE 1=1"
    params: list = []
    if tickers:
        q += f" AND ticker IN ({','.join('?' * len(tickers))})"
        params += tickers
    if start:
        q += " AND date >= ?"
        params.append(start)
    if end:
        q += " AND date <= ?"
        params.append(end)
    q += " ORDER BY ticker, date"
    return pd.read_sql_query(q, conn, params=params, parse_dates=["date"])


def load_clean(conn: sqlite3.Connection, tickers: list[str] | None = None, start: str | None = None, end: str | None = None) -> pd.DataFrame:
    q = "SELECT * FROM clean_prices WHERE 1=1"
    params: list = []
    if tickers:
        q += f" AND ticker IN ({','.join('?' * len(tickers))})"
        params += tickers
    if start:
        q += " AND date >= ?"
        params.append(start)
    if end:
        q += " AND date <= ?"
        params.append(end)
    q += " ORDER BY ticker, date"
    return pd.read_sql_query(q, conn, params=params, parse_dates=["date"])


def last_date_per_ticker(conn: sqlite3.Connection) -> dict[str, str]:
    rows = conn.execute("SELECT ticker, MAX(date) FROM clean_prices GROUP BY ticker").fetchall()
    return {t: d for t, d in rows if d}
