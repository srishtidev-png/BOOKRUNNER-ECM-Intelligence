"""Streamlit research dashboard."""
from contextlib import closing
from dataclasses import replace
from datetime import date
from statistics import median, quantiles
import os
import sqlite3

import altair as alt
import pandas as pd
import streamlit as st

from bookrunner import demo
from bookrunner.engine import Drivers, MIN_TERMINAL_SPREAD, Offer, book, cash_proxy, comparables, dcf, monte_carlo, reconcile, returns, weighted_cost_of_capital
from bookrunner.store import read_database, comparables_at, facts_at, market_at, precedents_at

MODULES = (
    "Transaction analysis", "DCF and comparable valuation", "Offering structure",
    "Primary and secondary issuance", "Underwriting economics", "Greenshoe", "Dilution",
    "Bookbuilding", "Investor allocation", "Aftermarket returns", "Geopolitical risk",
    "Scenario analysis",
)
FIRST_SESSION = "2023-09-14"
LABELS = {
    "historical": "Source-reported historical data",
    "derived": "Calculated from disclosed inputs",
    "assumed": "User-editable valuation assumptions",
    "synthetic": "Simulated data",
}

st.set_page_config(page_title="BOOKRUNNER", layout="wide", initial_sidebar_state="auto")
st.title("BOOKRUNNER")
st.caption("IPO & Equity Capital Markets Intelligence")
synthetic = st.sidebar.toggle("Offline synthetic demo")
cutoff = st.sidebar.date_input("Information available through (end of day)", date(2023, 9, 18))
module = st.sidebar.radio("Research modules", MODULES)
db_path = os.environ.get("BOOKRUNNER_DB", ":memory:")

facts, universe, market = [], [], []
if not synthetic:
    try:
        with closing(read_database(db_path)) as db:
            facts = [dict(row) for row in facts_at(db, cutoff)]
            universe = [dict(row) for row in precedents_at(db, cutoff)]
            market = [dict(row) for row in market_at(db, "ARM", cutoff)]
    except (ValueError, OSError, sqlite3.Error):
        st.error("The configured historical database could not be opened. Initialize a compatible database or switch to the offline demo.")
        st.stop()

issuer = "Illustrative Technology IPO" if synthetic else "Arm Holdings plc"
st.header(module)
st.caption(f"{issuer} · {cutoff:%d %b %Y} · {'Synthetic demo' if synthetic else 'Historical case study'}")

if synthetic:
    if cutoff < demo.DEMO_CUTOFF:
        st.info("Synthetic offering terms become available on 13 September 2023.")
        st.stop()
    values, offer = demo.DEMO_FACTS, demo.DEMO_OFFER
else:
    values = {row["metric"]: row["value"] for row in facts}
    if module == MODULES[0]:
        with st.expander("IPO precedents available at cutoff · 20-company research universe"):
            st.dataframe(universe, hide_index=True)
        with st.expander("Historical source ledger"):
            st.dataframe(facts, hide_index=True)
    if "primary_ads" not in values:
        st.info("The full terms and audited inputs enter the model on the SEC filing date, 14 September 2023.")
        if values:
            st.dataframe(facts, hide_index=True)
        st.stop()
    offer = Offer.from_facts(values)

actual_shoe = values.get("shoe_exercised")
applied_shoe = actual_shoe or 0
base = offer.calculate()
deal = offer.calculate(applied_shoe)
shares = deal["Post-offer ordinary shares"]
revenue = values["fy23_revenue"]
exposure = values["china_exposure"]
net_cash = 0 if synthetic else cash_proxy(values)


def metrics(keys, data=deal):
    cols = st.columns(min(3, len(keys)))
    for i, key in enumerate(keys):
        value = data[key]
        fmt = f"{value:.2%}" if " / " in key or key.endswith(("dilution", "spread")) else f"{value:,.2f}"
        cols[i % len(cols)].metric(key, fmt)


def table(rows):
    st.dataframe(rows, hide_index=True)


@st.cache_data
def simulate(revenue, shares, exposure, drivers):
    return monte_carlo(revenue, shares, exposure, drivers)


if module == MODULES[0]:
    metrics(("Gross proceeds", "Offer equity value", "ADS sold"))
    st.caption("Gross includes the shoe only once exercise is publicly confirmed.")
    if not synthetic:
        table([dict(check=k, passed=v) for k, v in reconcile(offer, values).items()])
elif module == MODULES[1]:
    st.caption(LABELS["assumed"])
    growth = st.slider("Annual revenue growth (%)", -10, 35, 15) / 100
    margin = st.slider("EBIT margin (%)", 10, 60, 38) / 100
    method = st.radio("Discount rate method", ["Direct WACC assumption", "Capital structure assumptions"])
    if method == "Capital structure assumptions":
        cost_equity = st.slider("Cost of equity (%)", 1.0, 35.0, 10.5) / 100
        cost_debt = st.slider("Pre-tax cost of debt (%)", 0.0, 25.0, 5.0) / 100
        debt_weight = st.slider("Debt as a share of market-value capital (%)", 0, 100, 15) / 100
        wacc = weighted_cost_of_capital(cost_equity, cost_debt, debt_weight, Drivers().tax)
    else:
        wacc = st.slider("WACC (%)", 6.0, 20.0, 9.5) / 100
    st.metric("Assumed WACC", f"{wacc:.2%}")
    if wacc < Drivers().terminal + MIN_TERMINAL_SPREAD - 1e-12:
        st.warning("WACC must exceed terminal growth by at least 0.50 percentage points.")
        st.stop()
    equity_bridge = st.number_input("Equity bridge (USD millions)", value=net_cash / 1e6) * 1e6
    model = dcf(revenue, shares, exposure, Drivers(growth=growth, margin=margin, wacc=wacc, net_cash=equity_bridge))
    st.metric("DCF equity value per ADS", f"${model['per_share'] * offer.ratio:,.2f}")
    table(model["forecast"])
    st.caption("Assumptions include 22% tax, reinvestment at 6% of sales and 3.5% terminal growth. The historical equity bridge starts with June cash and short-term investments before debt or other adjustments.")
    if synthetic:
        peers = demo.peers(cutoff)
    else:
        valuation_date = st.date_input("Comparable valuation date", cutoff, max_value=cutoff)
        with closing(read_database(db_path)) as db:
            peers = [dict(row) for row in comparables_at(db, cutoff, valuation_date)]
    if peers:
        table([{k: v for k, v in row.items() if k != "license_ref"} for row in peers])
        valuation = comparables(revenue, shares, peers, equity_bridge)
        if valuation:
            st.metric("Median EV / revenue", f"{valuation['Median EV / revenue']:.2f}×")
            st.metric("Illustrative implied equity value per ADS",
                      f"${valuation['Implied equity per share'] * offer.ratio:,.2f}")
    else:
        st.info("Historical comparable valuation requires sourced, dated enterprise values and aligned revenue. Synthetic multiples are available in demo mode.")
elif module == MODULES[2]:
    st.metric("Offer price per ADS", f"${offer.price:,.2f}")
    table([dict(tranche="Base", ads=offer.base), dict(tranche="Maximum shoe", ads=offer.shoe_max),
           dict(tranche="Confirmed shoe", ads=actual_shoe)])
    st.caption(f"One ADS represents {offer.ratio:g} ordinary share(s).")
elif module == MODULES[3]:
    metrics(("Primary ADS", "Secondary ADS", "Issuer gross sale proceeds",
             "Seller gross sale proceeds", "Issuer net before other expenses",
             "Seller net before other expenses"))
elif module == MODULES[4]:
    metrics(("Underwriting fee", "Gross spread", "Gross proceeds"))
    st.caption("Gross underwriting discount before syndicate expense and internal fee splits.")
elif module == MODULES[5]:
    fraction = st.slider("Illustrative shoe exercise (%)", 0, 100, 100)
    shoe = int(offer.shoe_max * fraction / 100)
    scenario = offer.calculate(shoe)
    st.write(f"Confirmed exercise: {actual_shoe:,.0f} ADS" if actual_shoe is not None
             else "Confirmed exercise is unavailable at this cutoff.")
    st.caption("Assumed exercise sensitivity · secondary shoe")
    metrics(("ADS sold", "Gross proceeds", "Underwriting fee"), scenario)
elif module == MODULES[6]:
    metrics(("Post-offer ordinary shares", "Primary issuance / post shares",
             "Award issuance / post shares", "Legacy holders ownership dilution",
             "Distributed ADS equivalent / post shares"))
    st.caption("Distributed ADS equivalent measures the offering size relative to share capital. Effective free float depends on holder restrictions.")
elif module in MODULES[7:9]:
    if not synthetic:
        st.metric("Disclosed non-binding cornerstone interest, maximum USD", f"${values['indicated_interest']:,.0f}")
        st.info("The cited disclosures give no investor order book or executed allocations. Demo mode shows the illustrative mechanics.")
    else:
        st.warning("Synthetic investor bids and allocations for the demo issuer.")
        orders = demo.orders(offer.price)
        price = st.slider("Synthetic test price (USD per ADS)", offer.price * .85, offer.price * 1.15, offer.price)
        coverage, allocations = book(price, int(offer.base), orders)
        st.metric("Synthetic coverage", f"{coverage:.2f}x")
        if module == MODULES[7]:
            curve = pd.DataFrame([dict(price=p, coverage=book(p, int(offer.base), orders)[0])
                                  for p in sorted({o["limit"] for o in orders} | {price})])
            st.altair_chart(alt.Chart(curve).mark_line(interpolate="step-before").encode(
                x=alt.X("price:Q", title="Test price (USD / ADS)", scale=alt.Scale(zero=False)),
                y=alt.Y("coverage:Q", title="Synthetic demand / base supply"),
                tooltip=[alt.Tooltip("price:Q", format=".2f"), alt.Tooltip("coverage:Q", format=".2f")],
            ).properties(height=260))
            table(curve.assign(classification="synthetic"))
        else:
            table(allocations)
elif module == MODULES[9]:
    if synthetic:
        st.warning("Synthetic closing prices and simulated returns. Dates represent illustrative weekdays.")
    rows = demo.prices(offer.price, FIRST_SESSION, cutoff) if synthetic else market
    performance = returns(rows, offer.price, FIRST_SESSION)
    if performance:
        frame = pd.DataFrame(performance)
        frame["session"] = pd.to_datetime(frame["session"])
        st.altair_chart(alt.Chart(frame).mark_line(point=True).encode(
            x=alt.X("session:T", title="Session date"),
            y=alt.Y("price_return:Q", title="Return vs. offer price", axis=alt.Axis(format="%")),
            tooltip=[alt.Tooltip("session:T", format="%Y-%m-%d"), alt.Tooltip("price_return:Q", format=".2%")],
        ).properties(height=260))
        table([{k: v for k, v in row.items() if k != "license_ref"} for row in performance])
        st.caption("Cumulative USD price return from offer price. Dividends and benchmark adjustment are excluded.")
    else:
        st.info("No licensed closing prices are loaded at this cutoff.")
elif module == MODULES[10]:
    shock = st.slider("Loss of revenue attributable to Arm China (%)" if not synthetic
                      else "Loss of revenue attributable to synthetic customer (%)", 0, 100, 30) / 100
    stressed = dcf(revenue, shares, exposure, Drivers(net_cash=net_cash, china_haircut=shock))
    st.metric("Customer revenue concentration", f"{exposure:.0%}")
    st.metric("Assumed company-wide first year revenue impact", f"{-exposure * shock:.1%}")
    st.metric("Stressed DCF value per ADS", f"${stressed['per_share'] * offer.ratio:,.2f}")
    st.caption("The assumed revenue shock persists through the forecast. Arm's prospectus discusses license dependence, governance and trade restrictions.")
else:
    drivers = Drivers(net_cash=net_cash)
    cases = {
        "Downside": replace(drivers, growth=.08, margin=.30, wacc=.12, china_haircut=.35),
        "Base": drivers,
        "Upside": replace(drivers, growth=.22, margin=.45, wacc=.085),
    }
    st.dataframe(
        [{"Case": key, "DCF per ADS (USD)": dcf(revenue, shares, exposure, driver)["per_share"] * offer.ratio}
         for key, driver in cases.items()],
        hide_index=True,
        column_config={"DCF per ADS (USD)": st.column_config.NumberColumn(format="%.2f")},
    )
    draws = pd.Series(simulate(revenue, shares, exposure, drivers)) * offer.ratio
    bands = quantiles(draws, n=100)
    st.caption("20,000 deterministic simulated DCF outcomes · seed 20230913 · assumed distributions")
    st.metric("Median value per ADS", f"${median(draws):,.2f}")
    st.write(f"5th–95th percentile: ${bands[4]:,.2f}–${bands[94]:,.2f}")
    bins = pd.cut(draws, bins=30).value_counts(sort=False)
    histogram = pd.DataFrame([dict(low=bucket.left, high=bucket.right, count=count, baseline=0)
                              for bucket, count in bins.items()])
    st.altair_chart(alt.Chart(histogram).mark_bar(color="#977841", orient="vertical").encode(
        x=alt.X("low:Q", title="Simulated DCF (USD / ADS)", axis=alt.Axis(tickCount=6)), x2="high:Q",
        y=alt.Y("count:Q", title="Draws"), y2="baseline:Q",
        tooltip=[alt.Tooltip("low:Q", format=".2f"), alt.Tooltip("high:Q", format=".2f"), "count:Q"],
    ).properties(height=260))

