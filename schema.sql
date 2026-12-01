-- Raw layer: exactly what the provider returned (plus ingest timestamp).
-- No transformation; this is the audit trail / reprocessing source.
CREATE TABLE IF NOT EXISTS raw_prices (
    ticker      TEXT NOT NULL,
    date        TEXT NOT NULL,
    open        REAL,
    high        REAL,
    low         REAL,
    close       REAL,
    adj_close   REAL,
    volume      REAL,
    dividends   REAL NOT NULL DEFAULT 0,
    stock_splits REAL NOT NULL DEFAULT 0,
    ingested_at TEXT NOT NULL,
    PRIMARY KEY (ticker, date)
);
-- Clean layer: validated, deduplicated, corporate-action-adjusted, featured.
CREATE TABLE IF NOT EXISTS clean_prices (
    ticker      TEXT NOT NULL,
    date        TEXT NOT NULL,
    open        REAL,
    high        REAL,
    low         REAL,
    close       REAL,
    adj_close   REAL,
    volume      REAL,
    adj_factor  REAL NOT NULL DEFAULT 1.0,
    adj_open    REAL,
    adj_high    REAL,
    adj_low     REAL,
    adj_volume  REAL,
    log_return  REAL,
    simple_return REAL,
    vol_21d     REAL,
    vol_63d     REAL,
    updated_at  TEXT NOT NULL,
    PRIMARY KEY (ticker, date)
);
CREATE INDEX IF NOT EXISTS idx_raw_ticker_date ON raw_prices(ticker, date);
CREATE INDEX IF NOT EXISTS idx_clean_ticker_date ON clean_prices(ticker, date);
CREATE TABLE IF NOT EXISTS tickers (
    ticker     TEXT PRIMARY KEY,
    active     INTEGER NOT NULL DEFAULT 1,
    first_date TEXT,
    last_date  TEXT
);
CREATE TABLE IF NOT EXISTS ingest_runs (
    run_id      TEXT PRIMARY KEY,
    started_at  TEXT NOT NULL,
    finished_at TEXT,
    mode        TEXT NOT NULL,
    n_tickers   INTEGER NOT NULL DEFAULT 0,
    n_rows_raw  INTEGER NOT NULL DEFAULT 0,
    n_rows_clean INTEGER NOT NULL DEFAULT 0,
    status      TEXT NOT NULL,
    error       TEXT
);
