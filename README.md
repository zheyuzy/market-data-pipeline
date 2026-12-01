# Market Data Pipeline

Daily equity OHLCV pipeline: Alpaca API → SQLite with a raw layer (exactly what the provider returned) and a clean layer (validated, corporate-action-adjusted, with returns and rolling volatility).

## How it works

1. `provider.py` fetches per-ticker history via the Alpaca Market Data API (raw bars plus `adjustment=all` bars for the adjusted close; keys from `ALPACA_API_KEY_ID` / `ALPACA_API_SECRET_KEY`).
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

Alpaca Market Data API docs; SQLite UPSERT docs; CRSP adjustment-factor method; pandas `pct_change` / rolling docs.

## Microstructure layer

Beyond OHLCV plumbing, the pipeline computes daily microstructure features most pipelines skip (`market_data/microstructure.py`):

- **Corwin-Schultz (2012) spread** from daily high-low ranges — a usable transaction-cost proxy when you only have daily bars.
- **Roll (1984) spread** from the negative autocovariance of price changes.
- **Amihud (2002) illiquidity** — |return| per dollar traded, 21-day rolling.
- **Kyle (1985) lambda** — rolling regression of price changes on signed volume (tick-rule signing), a daily price-impact proxy.

These feed realistic cost models in the backtests instead of a flat bps assumption.

## BTC sidekick (Deribit)

`btc_sidekick/` extends the pipeline to crypto using Deribit's public API (no key required):

- `deribit.py` — client for the BTC option chain (mark IV, bid/ask, open interest), DVOL volatility index, historical volatility and perp OHLCV.
- `pipeline.py` — snapshots the option chain and OHLCV into SQLite (`btc_option_chain`, `btc_ohlcv`) and computes the same microstructure features (Corwin-Schultz, Kyle lambda) on BTC.

Crypto trades 24/7, so annualisation uses 365 days and there are no corporate actions — the adjustment logic that matters for equities is replaced by funding/settlement awareness on perps.
