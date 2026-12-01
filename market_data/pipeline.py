from __future__ import annotations

import logging
import uuid
from datetime import date, datetime, timedelta, timezone

import pandas as pd

from .clean import clean_raw
from .config import DEFAULT_CONFIG, Config
from .db import get_conn, init_db, last_date_per_ticker, load_raw, upsert_clean, upsert_raw
from .features import add_features
from .provider import fetch_many

log = logging.getLogger(__name__)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _record_run(conn, run_id, started, mode, n_tickers, n_raw, n_clean, status, error=None):
    conn.execute(
        """INSERT OR REPLACE INTO ingest_runs (run_id,started_at,finished_at,mode,n_tickers,n_rows_raw,n_rows_clean,status,error) VALUES (?,?,?,?,?,?,?,?,?)""",
        (run_id, started, _now(), mode, n_tickers, n_raw, n_clean, status, error),
    )


def run_fetch(cfg: Config = DEFAULT_CONFIG, start: date | None = None, end: date | None = None) -> dict:
    init_db(cfg.db_path)
    end = end or date.today()
    start = start or (end - timedelta(days=cfg.lookback_days))
    run_id = uuid.uuid4().hex
    started = _now()
    raw = fetch_many(list(cfg.tickers), start, end)
    with get_conn(cfg.db_path) as conn:
        n_raw = upsert_raw(conn, raw)
        all_raw = load_raw(conn, list(cfg.tickers), start.isoformat(), end.isoformat())
        clean = add_features(clean_raw(all_raw, cfg.ffill_limit), cfg.vol_windows)
        n_clean = upsert_clean(conn, clean)
        for tk in cfg.tickers:
            sub = clean[clean["ticker"] == tk] if not clean.empty else clean
            first = sub["date"].min() if not sub.empty else None
            last = sub["date"].max() if not sub.empty else None
            conn.execute("INSERT OR REPLACE INTO tickers (ticker,active,first_date,last_date) VALUES (?,?,?,?)", (tk, 1, first, last))
        _record_run(conn, run_id, started, "fetch", len(cfg.tickers), n_raw, n_clean, "ok")
    return {"run_id": run_id, "n_raw": n_raw, "n_clean": n_clean}


def run_update(cfg: Config = DEFAULT_CONFIG) -> dict:
    init_db(cfg.db_path)
    run_id = uuid.uuid4().hex
    started = _now()
    end = date.today()
    with get_conn(cfg.db_path) as conn:
        last_map = last_date_per_ticker(conn)
    frames = []
    for tk in cfg.tickers:
        last = last_map.get(tk)
        start = (date.fromisoformat(last) - timedelta(days=cfg.update_lookback_days)) if last else (end - timedelta(days=cfg.lookback_days))
        df = fetch_many([tk], start, end)
        if not df.empty:
            frames.append(df)
    raw = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    with get_conn(cfg.db_path) as conn:
        n_raw = upsert_raw(conn, raw)
        all_raw = load_raw(conn, list(cfg.tickers))
        clean = add_features(clean_raw(all_raw, cfg.ffill_limit), cfg.vol_windows)
        n_clean = upsert_clean(conn, clean)
        _record_run(conn, run_id, started, "update", len(cfg.tickers), n_raw, n_clean, "ok")
    return {"run_id": run_id, "n_raw": n_raw, "n_clean": n_clean}
