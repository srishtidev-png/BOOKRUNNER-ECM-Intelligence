PRAGMA foreign_keys = ON;
CREATE TABLE source (
 id TEXT PRIMARY KEY, available TEXT NOT NULL, url TEXT NOT NULL, kind TEXT NOT NULL
);
CREATE TABLE fact (
 metric TEXT NOT NULL, value REAL NOT NULL, unit TEXT NOT NULL,
 period TEXT NOT NULL, source TEXT NOT NULL REFERENCES source(id),
 section TEXT NOT NULL, classification TEXT NOT NULL CHECK(classification='historical'),
 PRIMARY KEY(metric,source)
);
CREATE TABLE issuer (
 ticker TEXT PRIMARY KEY, name TEXT NOT NULL, segment TEXT NOT NULL,
 cik TEXT NOT NULL, role TEXT NOT NULL, available TEXT NOT NULL,
 prospectus_date TEXT NOT NULL CHECK(prospectus_date<=available),
 currency TEXT NOT NULL CHECK(currency='USD'),
 security_unit TEXT NOT NULL CHECK(security_unit IN ('ADS','share')),
 price REAL NOT NULL CHECK(price>0), base_units INTEGER NOT NULL CHECK(base_units>0),
 reported_base_gross REAL NOT NULL CHECK(reported_base_gross>0),
 prospectus TEXT NOT NULL, sec_index TEXT NOT NULL
);
CREATE TABLE market (
 ticker TEXT NOT NULL REFERENCES issuer(ticker), session TEXT NOT NULL,
 available TEXT NOT NULL CHECK(available >= session), close REAL NOT NULL CHECK(close>0),
 provider TEXT NOT NULL, license_ref TEXT NOT NULL,
 PRIMARY KEY(ticker,session,available)
);
CREATE TABLE comparable (
 ticker TEXT NOT NULL REFERENCES issuer(ticker),
 valuation_date TEXT NOT NULL, period TEXT NOT NULL, financial_available TEXT NOT NULL, available TEXT NOT NULL,
 ev_usd REAL NOT NULL CHECK(ev_usd>0), revenue_usd REAL NOT NULL CHECK(revenue_usd>0),
 financial_source TEXT NOT NULL, ev_source TEXT NOT NULL, license_ref TEXT NOT NULL,
 PRIMARY KEY(ticker,valuation_date,available),
 CHECK(period<=financial_available AND financial_available<=valuation_date AND valuation_date<=available)
);
