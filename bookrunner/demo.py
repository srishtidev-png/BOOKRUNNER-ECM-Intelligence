"""Deterministic illustrative inputs. No real investor names or quotes."""
from datetime import date, timedelta
from random import Random

from .engine import Offer, SEED

DEMO_OFFER = Offer(40, 10_000_000, 6_000_000, 1_500_000, 2.4, 75_000_000, 500_000)
DEMO_FACTS = dict(fy23_revenue=650_000_000, china_exposure=.18, shoe_exercised=750_000)
DEMO_CUTOFF = date(2023, 9, 13)


def orders(price):
    rng = Random(SEED)
    return [dict(account=f"SIM-{i:03}", classification="synthetic", segment=("Long-only", "Multi-strategy", "Retail")[i % 3],
                 quantity=rng.randint(500_000, 12_000_000),
                 limit=round(price * rng.uniform(.85, 1.15), 2))
            for i in range(1, 31)]


def peers(cutoff):
    return [dict(ticker=f"SIM-{i}", revenue_usd=i * 100_000_000,
                 ev_usd=i * 100_000_000 * multiple, available=str(cutoff),
                 classification="synthetic")
            for i, multiple in enumerate((8, 12, 14, 19, 22), 1)]


def prices(price, first, cutoff):
    rng = Random(SEED)
    session, close = date.fromisoformat(first), price
    rows = []
    while session <= cutoff and len(rows) < 60:
        if session.weekday() < 5:
            close *= 1 + rng.uniform(-.045, .055)
            rows.append(dict(session=str(session), close=round(close, 2), classification="synthetic"))
        session += timedelta(days=1)
    return rows

