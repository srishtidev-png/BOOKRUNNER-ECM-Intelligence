"""Amounts are USD, shares are ordinary unless explicitly labeled ADS."""
from dataclasses import dataclass, replace
from math import isclose, isfinite
from random import Random
from statistics import median

SEED = 20230913
DRAWS = 20_000
MIN_TERMINAL_SPREAD = .005


@dataclass(frozen=True)
class Offer:
    price: float
    base: int
    primary: int
    shoe_max: int
    spread: float
    opening: int
    awards: int
    ratio: float = 1

    @classmethod
    def from_facts(cls, facts):
        return cls(*(facts[k] for k in (
            "offer_price", "base_ads", "primary_ads", "shoe_max", "spread_per_ads",
            "opening_shares", "award_shares", "ads_ratio",
        )))

    def calculate(self, shoe=0, primary_shoe=0):
        quantities = (self.base, self.primary, self.shoe_max, self.opening, self.awards, shoe, primary_shoe)
        if (not all(isfinite(x) and x == int(x) for x in quantities)
                or not all(isfinite(x) for x in vars(self).values())
                or not 0 <= self.primary <= self.base
                or not 0 <= primary_shoe <= shoe <= self.shoe_max
                or not 0 <= self.spread <= self.price
                or self.price <= 0 or self.ratio <= 0 or self.opening <= 0
                or self.base <= 0 or self.awards < 0
                or (self.base + shoe - self.primary - primary_shoe) * self.ratio > self.opening):
            raise ValueError("Invalid offering terms")
        primary = self.primary + primary_shoe
        volume = self.base + shoe
        secondary = volume - primary
        post = self.opening + primary * self.ratio + self.awards
        gross, fee = volume * self.price, volume * self.spread
        return {
            "ADS sold": volume, "Primary ADS": primary, "Secondary ADS": secondary,
            "Gross proceeds": gross, "Underwriting fee": fee,
            "Issuer gross sale proceeds": primary * self.price,
            "Seller gross sale proceeds": secondary * self.price,
            "Issuer net before other expenses": primary * (self.price - self.spread),
            "Seller net before other expenses": secondary * (self.price - self.spread),
            "Post-offer ordinary shares": post, "Offer equity value": post * self.price / self.ratio,
            "Distributed ADS equivalent / post shares": volume * self.ratio / post,
            "Primary issuance / post shares": primary * self.ratio / post,
            "Award issuance / post shares": self.awards / post,
            "Legacy holders ownership dilution": (primary * self.ratio + self.awards) / post,
            "Gross spread": self.spread / self.price,
        }


def reconcile(offer, facts):
    base = offer.calculate()
    actual = offer.calculate(facts.get("shoe_exercised", 0))
    comparisons = {
        "Base gross vs prospectus": (base["Gross proceeds"], facts["reported_base_gross"]),
        "Base fee vs prospectus": (base["Underwriting fee"], facts["reported_base_fee"]),
        "Ordinary shares vs prospectus": (base["Post-offer ordinary shares"], facts["reported_post_shares"]),
        "Proceeds waterfall": (actual["Gross proceeds"], actual["Underwriting fee"]
                                + actual["Issuer net before other expenses"]
                                + actual["Seller net before other expenses"]),
    }
    if "closed_ads" in facts:
        comparisons["ADS vs closing release"] = (actual["ADS sold"], facts["closed_ads"])
    if "reported_closed_gross" in facts:
        comparisons["Closed gross vs 20-F"] = (actual["Gross proceeds"], facts["reported_closed_gross"])
    if "reported_issuer_proceeds" in facts:
        comparisons["Issuer gross vs prospectus"] = (actual["Issuer gross sale proceeds"], facts["reported_issuer_proceeds"])
    if "reported_base_seller_net" in facts:
        comparisons["Base seller proceeds vs prospectus"] = (
            base["Seller net before other expenses"], facts["reported_base_seller_net"])
    return {key: isclose(a, b, rel_tol=0, abs_tol=.01) for key, (a, b) in comparisons.items()}


@dataclass(frozen=True)
class Drivers:
    growth: float = .15
    margin: float = .38
    tax: float = .22
    reinvestment: float = .06
    wacc: float = .095
    terminal: float = .035
    net_cash: float = 0
    china_haircut: float = 0


def cash_proxy(facts):
    """Require disclosed liquid assets in historical mode."""
    return facts["cash_and_equivalents"] + facts["short_term_investments"]


def weighted_cost_of_capital(cost_equity, cost_debt, debt_weight, tax):
    """Use market-value financing weights and after-tax cost of debt."""
    if not all(isfinite(x) and 0 <= x <= 1 for x in (cost_equity, cost_debt, debt_weight, tax)):
        raise ValueError("Capital costs, debt weight, and tax must be fractions between zero and one")
    return (1 - debt_weight) * cost_equity + debt_weight * cost_debt * (1 - tax)


def dcf(revenue, shares, exposure, drivers=Drivers()):
    if (not all(isfinite(v) for v in (*vars(drivers).values(), revenue, shares, exposure))
            or not 0 <= exposure <= 1 or revenue <= 0 or shares <= 0
            or not 0 <= drivers.china_haircut <= 1
            or not 0 <= drivers.tax <= 1 or drivers.reinvestment < 0
            or not -1 < drivers.growth <= 1 or not -1 <= drivers.margin <= 1
            or not 0 <= drivers.terminal < drivers.wacc <= 1
            or drivers.wacc - drivers.terminal < MIN_TERMINAL_SPREAD - 1e-12):
        raise ValueError("Invalid DCF inputs")
    revenue *= 1 - exposure * drivers.china_haircut
    forecast = []
    for year in range(1, 6):
        revenue *= 1 + drivers.growth
        ebit = revenue * drivers.margin
        nopat = ebit * (1 - drivers.tax)
        fcf = nopat - revenue * drivers.reinvestment
        pv = fcf / (1 + drivers.wacc) ** year
        forecast.append(dict(year=year, revenue=revenue, ebit=ebit, nopat=nopat, fcf=fcf, pv=pv))
    terminal_pv = (fcf * (1 + drivers.terminal) / (drivers.wacc - drivers.terminal)
                   / (1 + drivers.wacc) ** 5)
    ev = terminal_pv + sum(row["pv"] for row in forecast)
    equity = ev + drivers.net_cash
    if not all(isfinite(x) for x in (terminal_pv, ev, equity, equity / shares)):
        raise ValueError("DCF result is outside the supported numerical range")
    return dict(forecast=forecast, terminal_pv=terminal_pv, ev=ev, equity=equity, per_share=equity / shares)


def monte_carlo(revenue, shares, exposure, base=Drivers()):
    dcf(revenue, shares, exposure, base)
    rng = Random(SEED)
    outcomes = []
    for _ in range(DRAWS):
        sentiment = rng.gauss(0, 1)
        growth = min(.35, max(-.10, base.growth + .045 * sentiment))
        margin = min(.60, max(.10, base.margin + .035 * sentiment + .025 * rng.gauss(0, 1)))
        wacc = min(1, max(base.terminal + .02, base.wacc - .01 * sentiment + .012 * rng.gauss(0, 1)))
        shock = rng.uniform(.15, .55) if rng.random() < .25 else 0
        drivers = replace(base, growth=growth, margin=margin, wacc=wacc,
                          china_haircut=max(base.china_haircut, shock))
        outcomes.append(dcf(revenue, shares, exposure, drivers)["per_share"])
    return outcomes


def comparables(revenue, shares, rows, net_cash=0):
    if not all(isfinite(x) for x in (revenue, shares, net_cash)) or revenue <= 0 or shares <= 0:
        raise ValueError("Invalid target revenue, share count, or equity bridge")
    multiples = []
    for row in rows:
        ev, sales = row["ev_usd"], row["revenue_usd"]
        if isfinite(ev) and isfinite(sales) and ev > 0 and sales > 0 and isfinite(ev / sales):
            multiples.append(ev / sales)
    if not multiples:
        return None
    multiple = median(multiples)
    return {"Median EV / revenue": multiple, "Implied EV": multiple * revenue,
            "Implied equity per share": (multiple * revenue + net_cash) / shares}


def book(price, supply, orders):
    """Illustrative pro-rata allocation with deterministic largest-remainder rounding."""
    if type(supply) is not int or supply <= 0 or not isfinite(price) or price <= 0:
        raise ValueError("Supply must be a positive integer and price must be finite and positive")
    eligible = []
    accounts = set()
    for row in orders:
        account, quantity, limit = row["account"], row["quantity"], row["limit"]
        if (not account or account in accounts or type(quantity) is not int or quantity <= 0
                or not isfinite(limit) or limit <= 0):
            raise ValueError("Each bid must have a unique account, positive whole ADSs, and a finite positive limit")
        accounts.add(account)
        if limit >= price:
            eligible.append(row)
    eligible.sort(key=lambda row: row["account"])
    demand = sum(row["quantity"] for row in eligible)
    allocated = min(demand, supply)
    quotas = [divmod(row["quantity"] * allocated, demand) for row in eligible] if demand else []
    floors = [q for q, _ in quotas]
    order = sorted(range(len(quotas)), key=lambda i: (-quotas[i][1], i))
    for i in order[:allocated - sum(floors)]:
        floors[i] += 1
    return demand / supply, [dict(row, allocated=n) for row, n in zip(eligible, floors)]


def returns(rows, price, first_session):
    if not isfinite(price) or price <= 0:
        raise ValueError("Price must be positive")
    return [dict(row, price_return=row["close"] / price - 1)
            for row in rows if row["session"] >= first_session]

