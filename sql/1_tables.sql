-- One table for each CSV file. All amounts are in US$ million.

CREATE TABLE business_days (day TEXT PRIMARY KEY);

CREATE TABLE entities (
    entity_id   TEXT PRIMARY KEY,
    entity_name TEXT NOT NULL,
    kind        TEXT NOT NULL
);

CREATE TABLE trades (
    trade_id             TEXT PRIMARY KEY,
    product              TEXT NOT NULL,
    counterparty_id      TEXT NOT NULL,   -- may be missing from entities: that is a data error to catch
    proceeds_to_id       TEXT NOT NULL,   -- who actually ends up with the money
    trade_date           TEXT NOT NULL,
    maturity_date        TEXT,
    agreed_amount        REAL NOT NULL,   -- loan amount, line size or purchase price
    low_quality          TEXT,
    agreed_before_affiliate_bought TEXT,
    market_terms_checked TEXT,
    booked_as_affiliate  TEXT
);

-- No primary key here on purpose. The feed can contain duplicates and we want to see them.
CREATE TABLE daily_positions (as_of_date TEXT, trade_id TEXT, balance REAL);

CREATE TABLE general_ledger (as_of_date TEXT, entity_id TEXT, product TEXT, gl_balance REAL);

CREATE TABLE collateral (
    collateral_id   TEXT,
    trade_id        TEXT,
    collateral_type TEXT,
    issuer_id       TEXT,
    valued_on       TEXT,
    market_value    REAL,
    senior_claims   REAL
);

CREATE TABLE capital (
    report_date TEXT, filed_on TEXT, tier1 REAL, tier2 REAL,
    allowance_not_in_tier2 REAL, financial_subsidiary_addback REAL
);

CREATE TABLE product_rules (
    product TEXT PRIMARY KEY, counts_toward_limits TEXT, needs_collateral TEXT,
    needs_market_terms TEXT, rule TEXT
);

CREATE TABLE collateral_rules (
    collateral_type TEXT PRIMARY KEY, required_pct REAL, reduces_limit_use TEXT, rule TEXT
);

CREATE TABLE settings (name TEXT PRIMARY KEY, value REAL, note TEXT);
