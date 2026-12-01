from __future__ import annotations

import argparse
import logging
import sys
from datetime import date

from .config import config_from_overrides
from .db import get_conn, init_db, load_clean
from .pipeline import run_fetch, run_update


def _parse_date(s: str) -> date:
    return date.fromisoformat(s)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="market-data", description="Market data pipeline CLI")
    p.add_argument("--db", default=None)
    p.add_argument("--tickers", default=None, help="Comma-separated")
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--start", type=_parse_date, default=None)
    f.add_argument("--end", type=_parse_date, default=None)
    sub.add_parser("update")
    q = sub.add_parser("query")
    q.add_argument("--ticker", default=None)
    q.add_argument("--start", default=None)
    q.add_argument("--end", default=None)
    q.add_argument("--out", default=None)
    q.add_argument("--head", type=int, default=20)
    return p


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    args = build_parser().parse_args(argv)
    tickers = [t.strip() for t in args.tickers.split(",")] if getattr(args, "tickers", None) else None
    cfg = config_from_overrides(db_path=args.db, tickers=tickers)
    if args.cmd == "fetch":
        res = run_fetch(cfg, start=args.start, end=args.end)
        print(f"fetch ok: {res}")
        return 0
    if args.cmd == "update":
        res = run_update(cfg)
        print(f"update ok: {res}")
        return 0
    if args.cmd == "query":
        init_db(cfg.db_path)
        with get_conn(cfg.db_path) as conn:
            df = load_clean(conn, [args.ticker] if args.ticker else list(cfg.tickers), args.start, args.end)
        if args.out:
            df.to_csv(args.out, index=False)
            print(f"wrote {len(df)} rows to {args.out}")
        else:
            print(df.head(args.head).to_string(index=False))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
