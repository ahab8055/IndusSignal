-- data/psxbot.db schema (docs/40 Logic/Storage Schema.md). Bump user_version on change.

CREATE TABLE IF NOT EXISTS prices (           -- raw, never adjusted (FR-DATA-01..04)
    symbol TEXT NOT NULL,
    date TEXT NOT NULL,
    open REAL, high REAL, low REAL, close REAL, volume REAL,
    is_anomaly INTEGER NOT NULL DEFAULT 0,
    source TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    PRIMARY KEY (symbol, date)
);

CREATE TABLE IF NOT EXISTS index_prices (     -- FR-DATA-06
    index_name TEXT NOT NULL,
    date TEXT NOT NULL,
    close REAL NOT NULL,
    fetched_at TEXT NOT NULL,
    PRIMARY KEY (index_name, date)
);

CREATE TABLE IF NOT EXISTS corporate_actions (  -- mirrored from config.yaml each run
    symbol TEXT NOT NULL,
    ex_date TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('bonus', 'split', 'right', 'dividend')),
    ratio REAL,
    amount REAL,
    PRIMARY KEY (symbol, ex_date, type)
);

CREATE TABLE IF NOT EXISTS headlines (
    id INTEGER PRIMARY KEY,
    fetched_at TEXT NOT NULL,
    published_at TEXT,
    source TEXT,
    title TEXT NOT NULL,
    link TEXT,
    symbol TEXT,
    scope TEXT,
    score REAL,
    news_model TEXT,
    UNIQUE (link, symbol)
);

CREATE TABLE IF NOT EXISTS fundamentals_snapshots (
    date TEXT NOT NULL,
    symbol TEXT NOT NULL,
    pe REAL, dividend_yield REAL, roe REAL,
    source TEXT,
    PRIMARY KEY (date, symbol)
);

CREATE TABLE IF NOT EXISTS macro_inputs (
    date TEXT NOT NULL,
    key TEXT NOT NULL,
    value REAL,
    source TEXT,
    PRIMARY KEY (date, key)
);

CREATE TABLE IF NOT EXISTS signals (
    id INTEGER PRIMARY KEY,
    date TEXT NOT NULL,
    symbol TEXT NOT NULL,
    horizon TEXT NOT NULL CHECK (horizon IN ('short', 'long')),
    action TEXT NOT NULL CHECK (action IN ('BUY', 'HOLD', 'SELL')),
    score REAL NOT NULL,
    confidence TEXT,
    price REAL,
    stop REAL,
    target REAL,
    factor_scores TEXT,       -- JSON
    model_version TEXT,
    news_model TEXT,
    ret_5d REAL,
    ret_20d REAL,
    reasons TEXT,             -- JSON list (v2)
    shares INTEGER,           -- v2
    UNIQUE (date, symbol, horizon)
);

CREATE TABLE IF NOT EXISTS user_trades (
    id INTEGER PRIMARY KEY,
    signal_id INTEGER REFERENCES signals(id),
    date TEXT NOT NULL,
    symbol TEXT NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('BUY', 'SELL')),
    shares INTEGER NOT NULL,
    price REAL NOT NULL,
    note TEXT
);

CREATE TABLE IF NOT EXISTS llm_spend (
    id INTEGER PRIMARY KEY,
    date TEXT NOT NULL,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    tokens_in INTEGER, tokens_out INTEGER,
    usd REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS backtest_runs (
    run_id INTEGER PRIMARY KEY,
    run_at TEXT NOT NULL,
    symbol TEXT NOT NULL,
    params TEXT,              -- JSON
    stats TEXT,               -- JSON
    costs_version TEXT
);

PRAGMA user_version = 2;
