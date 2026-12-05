"""Local seed database and point-in-time query boundary."""
import csv
import json
import math
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
SCHEMA_VERSION = 2


def _validate_schema(db):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version != SCHEMA_VERSION:
        raise ValueError(f"Database schema {version} is incompatible. Initialize a new database and re-import operator data.")


def read_database(path=":memory:"):
    if str(path) == ":memory:":
        return build_database()
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        _validate_schema(db)
    except Exception:
        db.close()
        raise
    return db


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def build_database(path=":memory:"):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    try:
        db.execute("BEGIN IMMEDIATE")
        exists = db.execute(
            "SELECT 1 FROM sqlite_schema WHERE type='table' AND name='source'"
        ).fetchone()
        if not exists:
            with db:
                for statement in (DATA / "schema.sql").read_text().split(";"):
                    if statement.strip():
                        db.execute(statement)
                sources = json.loads((DATA / "sources.json").read_text())
                db.executemany("INSERT INTO source VALUES (:id,:available,:url,:kind)", sources)
                db.executemany(
                    "INSERT INTO fact VALUES (:metric,:value,:unit,:period,:source,:section,'historical')",
                    read_csv(DATA / "arm.csv"),
                )
                db.executemany(
                    """INSERT INTO issuer VALUES (:ticker,:name,:segment,:cik,:role,:available,
                       :prospectus_date,:currency,:security_unit,:price,:base_units,:reported_base_gross,
                       :prospectus,:sec_index)""",
                    read_csv(DATA / "universe.csv"),
                )
                db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        _validate_schema(db)
        db.commit()
    except Exception:
        db.close()
        raise
    return db


def cutoff_iso(cutoff):
    return date.fromisoformat(str(cutoff)).isoformat()


def facts_at(db, cutoff):
    cutoff = cutoff_iso(cutoff)
    return db.execute(
        """SELECT f.*, s.available, s.url FROM fact f JOIN source s ON f.source=s.id
           WHERE f.period<=? AND s.available<=? ORDER BY s.available, f.source""",
        (cutoff, cutoff),
    ).fetchall()


def values_at(db, cutoff):
    return {row["metric"]: row["value"] for row in facts_at(db, cutoff)}


def precedents_at(db, cutoff):
    return db.execute(
        """SELECT *, ROUND(price*base_units,2) AS base_gross_usd FROM issuer
           WHERE available<=? ORDER BY ticker""",
        (cutoff_iso(cutoff),),
    ).fetchall()


def import_market(db, path, provider, license_ref):
    """Load operator-entitled USD unadjusted closing prices and availability dates."""
    if not provider.strip() or not license_ref.strip():
        raise ValueError("Provider and license reference are required")
    batch = []
    for row in read_csv(path):
        session, available = map(cutoff_iso, (row["session"], row["available"]))
        close = float(row["close"])
        if not math.isfinite(close) or close <= 0 or available < session:
            raise ValueError(f"Invalid price or availability on {session}")
        batch.append((row["ticker"], session, available, close, provider, license_ref))
    with db:
        db.executemany("INSERT INTO market VALUES (?,?,?,?,?,?)", batch)
    return len(batch)


def market_at(db, ticker, cutoff):
    cutoff = cutoff_iso(cutoff)
    return db.execute(
        """SELECT m.* FROM market m WHERE ticker=? AND session<=? AND available<=?
           AND available=(SELECT max(v.available) FROM market v
           WHERE v.ticker=m.ticker AND v.session=m.session AND v.available<=?)
           ORDER BY session""",
        (ticker, cutoff, cutoff, cutoff),
    ).fetchall()


def import_comparables(db, path):
    batch = []
    for row in read_csv(path):
        valuation, period, financial_available, available = (
            cutoff_iso(row[k]) for k in ("valuation_date", "period", "financial_available", "available"))
        ev, revenue = (float(row[k]) for k in ("ev_usd", "revenue_usd"))
        evidence = [row[k].strip() for k in ("financial_source", "ev_source", "license_ref")]
        if not period <= financial_available <= valuation <= available or not all(evidence):
            raise ValueError("Comparable dates and source references are required")
        if not all(math.isfinite(x) and x > 0 for x in (ev, revenue)):
            raise ValueError("EV and trailing revenue must be positive, finite USD values")
        batch.append((row["ticker"], valuation, period, financial_available, available, ev, revenue, *evidence))
    with db:
        db.executemany("INSERT INTO comparable VALUES (?,?,?,?,?,?,?,?,?,?)", batch)
    return len(batch)


def comparables_at(db, cutoff, valuation_date):
    cutoff, valuation_date = map(cutoff_iso, (cutoff, valuation_date))
    return db.execute(
        """SELECT c.* FROM comparable c JOIN issuer i ON c.ticker=i.ticker
           WHERE c.ticker<>'ARM' AND i.available<=c.valuation_date AND c.valuation_date=?
           AND c.valuation_date<=? AND c.available<=? AND c.available=(
             SELECT max(v.available) FROM comparable v WHERE c.ticker=v.ticker
             AND c.valuation_date=v.valuation_date AND v.available<=?)
           ORDER BY c.ticker""",
        (valuation_date, cutoff, cutoff, cutoff),
    ).fetchall()


def snapshot(cutoff, path=":memory:"):
    with closing(build_database(path)) as db:
        return values_at(db, cutoff)

