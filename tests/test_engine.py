from dataclasses import replace
from math import isfinite
import unittest

from bookrunner import demo
from bookrunner.engine import Drivers, Offer, book, cash_proxy, comparables, dcf, monte_carlo, reconcile, returns, weighted_cost_of_capital
from bookrunner.store import snapshot


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.facts = snapshot("2024-05-29")
        self.offer = Offer.from_facts(self.facts)

    def test_reconciliation(self):
        self.assertTrue(all(reconcile(self.offer, self.facts).values()))
        wrong = dict(self.facts, reported_base_fee=1)
        self.assertFalse(reconcile(self.offer, wrong)["Base fee vs prospectus"])

    def test_secondary_sale_and_awards(self):
        deal = self.offer.calculate(7_000_000)
        self.assertEqual(deal["Gross proceeds"], 5_227_500_000)
        self.assertEqual(deal["Issuer net before other expenses"], 0)
        self.assertEqual(deal["Underwriting fee"], 104_550_000)
        self.assertEqual(deal["Post-offer ordinary shares"], 1_026_054_856)
        self.assertGreater(deal["Legacy holders ownership dilution"], 0)

    def test_primary_shoe_and_bounds(self):
        model = demo.DEMO_OFFER
        self.assertEqual(model.calculate(10, 10)["Primary ADS"], model.primary + 10)
        with self.assertRaises(ValueError):
            model.calculate(model.shoe_max + 1)

    def test_dcf_sensitivity_and_invalid_terminal(self):
        inputs = 2.679e9, 1.026e9, .24
        self.assertGreater(dcf(*inputs)["per_share"], dcf(*inputs, Drivers(china_haircut=.3))["per_share"])
        with self.assertRaises(ValueError):
            dcf(*inputs, replace(Drivers(), terminal=.11))

    def test_monte_carlo_reproducible(self):
        inputs = 2.679e9, 1.026e9, .24
        a = monte_carlo(*inputs)
        self.assertEqual(len(a), 20_000)
        self.assertTrue(all(isfinite(x) for x in a))
        self.assertEqual(a, monte_carlo(*inputs))

    def test_integer_allocation(self):
        orders = [dict(account=str(i), limit=50, quantity=1) for i in range(3)]
        coverage, allocations = book(50, 2, orders)
        self.assertEqual(coverage, 1.5)
        self.assertEqual([r["allocated"] for r in allocations], [1, 1, 0])
        self.assertEqual(book(51, 2, orders), (0, []))
        self.assertEqual(sum(r["allocated"] for r in book(50, 5, orders)[1]), 3)

    def test_comparable_median_and_returns(self):
        result = comparables(100, 10, demo.peers("2023-09-14"))
        self.assertEqual(result["Implied equity per share"], 140)
        self.assertIsNone(comparables(100, 10, []))
        rows = [{"session": "2023-09-14", "close": 55}]
        self.assertAlmostEqual(returns(rows, 50, "2023-09-14")[0]["price_return"], .1)

    def test_wacc_and_closed_form_dcf(self):
        self.assertAlmostEqual(weighted_cost_of_capital(.12, .06, .25, .25), .10125)
        self.assertEqual(weighted_cost_of_capital(.12, .06, 0, .25), .12)
        with self.assertRaises(ValueError):
            weighted_cost_of_capital(.12, .06, 1.01, .25)
        # Perpetual level annual free cash flow of $30, starting one year from valuation.
        drivers = Drivers(growth=0, margin=.4, tax=.25, reinvestment=0,
                          wacc=.1, terminal=0, net_cash=-50)
        valuation = dcf(100, 10, 0, drivers)
        self.assertAlmostEqual(valuation["ev"], 300)
        self.assertAlmostEqual(valuation["equity"], 250)
        self.assertAlmostEqual(valuation["per_share"], 25)
        self.assertAlmostEqual(cash_proxy(self.facts), 2_049_000_000)
        with self.assertRaises(KeyError):
            cash_proxy({"cash_and_equivalents": 10})

    def test_numerical_and_quantity_guards(self):
        with self.assertRaises(ValueError):
            dcf(100, 10, 0, Drivers(wacc=.03501, terminal=.035))
        with self.assertRaises(ValueError):
            dcf(100, 10, 0, Drivers(net_cash=float("inf")))
        with self.assertRaises(ValueError):
            monte_carlo(100, 10, 0, Drivers(wacc=.03, terminal=.04))
        with self.assertRaises(ValueError):
            self.offer.calculate(1.5)
        with self.assertRaises(ValueError):
            replace(self.offer, opening=1).calculate()
        self.assertIsNone(comparables(100, 10, [{"ev_usd": float("inf"), "revenue_usd": 5}]))
        self.assertEqual(dcf(100, 10, 1, Drivers(china_haircut=1))["ev"], 0)

    def test_allocation_ties_and_bad_bids(self):
        bids = [dict(account="B", limit=50, quantity=2), dict(account="A", limit=50, quantity=2)]
        _, allocated = book(50, 3, bids)
        self.assertEqual([(r["account"], r["allocated"]) for r in allocated], [("A", 2), ("B", 1)])
        self.assertEqual(book(50, 3, list(reversed(bids)))[1], allocated)
        with self.assertRaises(ValueError):
            book(50, 3, bids + [bids[0]])
        with self.assertRaises(ValueError):
            book(50, 3, [dict(bids[0], quantity=-1)])
        with self.assertRaises(ValueError):
            book(float("nan"), 3, bids)

    def test_ads_conversion_and_ownership_bridge(self):
        offer = Offer(40, 100, 60, 20, 2, 1000, 20, ratio=2)
        values = offer.calculate(10, 5)
        self.assertEqual(values["Post-offer ordinary shares"], 1150)
        self.assertEqual(values["Offer equity value"], 23_000)
        self.assertEqual(values["Issuer gross sale proceeds"], 2600)
        self.assertEqual(values["Seller gross sale proceeds"], 1800)
        self.assertAlmostEqual(values["Legacy holders ownership dilution"],
                               values["Primary issuance / post shares"] + values["Award issuance / post shares"])

