# Market Data Pipeline

Daily equity OHLCV pipeline: yfinance → SQLite with a raw layer (exactly what the provider returned) and a clean layer (validated, corporate-action-adjusted, with returns and rolling volatility).

## How it works

1. `provider.py` fetches per-ticker history via yfinance (`auto_adjust=False`, `actions=True` so dividends and splits are kept).
2. `db.py` stores rows in `raw_prices` with idempotent upserts on `(ticker, date)` — re-running never duplicates.
3. `clean.py` drops invalid rows (non-positive prices, high < low), forward-fills gaps up to 5 days, and adjusts OHL by `adj_close / close` and volume by the cumulative split factor.
4. `features.py` adds log/simple returns and annualised 21d/63d rolling volatility.
5. `pipeline.py` runs fetch (backfill) and update (incremental, 10-day overlap), recording each run in `ingest_runs`.

## Usage

```sh
pip install -r requirements.txt
python -m market_data.cli fetch
python -m market_data.cli update
python -m market_data.cli query --ticker AAPL --head 10
pytest -v
```

## Caveats

Yahoo data is unofficial and revises Adj Close over time; delisted tickers have gaps (survivorship bias); the business-day calendar helper ignores market holidays.

## Sources

yfinance docs; SQLite UPSERT docs; CRSP adjustment-factor method; pandas `pct_change` / rolling docs.
