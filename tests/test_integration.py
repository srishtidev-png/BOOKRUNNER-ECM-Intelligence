from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import pymupdf as fitz
from openpyxl import load_workbook
from pptx import Presentation
from streamlit.testing.v1 import AppTest

from bookrunner.publications import build_outputs
from bookrunner.store import build_database, comparables_at, import_comparables, import_market, market_at, precedents_at, read_database, snapshot

ROOT = Path(__file__).resolve().parents[1]


class IntegrationTests(unittest.TestCase):
    def test_cutoff(self):
        self.assertNotIn("offer_price", snapshot("2023-09-12"))
        self.assertEqual(snapshot("2023-09-13")["offer_price"], 51)
        self.assertNotIn("primary_ads", snapshot("2023-09-13"))
        self.assertNotIn("shoe_exercised", snapshot("2023-09-17"))
        self.assertEqual(snapshot("2023-09-18")["shoe_exercised"], 7_000_000)
        self.assertNotIn("reported_closed_gross", snapshot("2024-05-28"))

    def test_licensed_import_and_vintages(self):
        with TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "local.sqlite"
            market = Path(tmp) / "prices.csv"
            market.write_text("ticker,session,available,close\nARM,2023-09-14,2023-09-15,60\nARM,2023-09-14,2023-09-18,61\n")
            with closing(build_database(db_path)) as db:
                self.assertEqual(db.execute("select count(*) from issuer").fetchone()[0], 20)
                with self.assertRaises(ValueError):
                    import_market(db, market, "example", "")
                self.assertEqual(import_market(db, market, "test fixture", "test-only"), 2)
                self.assertEqual(market_at(db, "ARM", "2023-09-14"), [])
                market.write_text("ticker,session,available,close\nARM,2023-09-18,2023-09-18,63\nARM,2023-09-14,2023-09-18,64\n")
                with self.assertRaisesRegex(Exception, "UNIQUE"):
                    import_market(db, market, "test fixture", "test-only")
                self.assertEqual(len(market_at(db, "ARM", "2023-09-18")), 1)
            with closing(read_database(db_path)) as db:
                self.assertEqual(market_at(db, "ARM", "2023-09-15")[0]["close"], 60)
                self.assertEqual(market_at(db, "ARM", "2023-09-18")[0]["close"], 61)

    def test_artifact_outputs(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            build_outputs(path)
            model = path / "BOOKRUNNER_Model.xlsx"
            with open(model, "rb") as stream:
                wb = load_workbook(stream)
                self.assertEqual(wb["Cover"]["C9"].value, "=Build!C11")
                self.assertIn("Assumptions!", wb["Build"]["G23"].value)
                wb.close()
            with open(model, "rb") as stream:
                wb = load_workbook(stream, data_only=True)
                self.assertEqual(wb["Cover"]["C9"].value, 5_227_500_000)
                self.assertTrue(all(wb["Audit"][f"C{i}"].value is True for i in range(5, 13)))
                self.assertTrue(all(wb["Precedents"][f"M{i}"].value is True for i in range(5, 25)))
                self.assertAlmostEqual(wb["Assumptions"]["C18"].value, .095)
                wb.close()
            with fitz.open(path / "BOOKRUNNER_Research.pdf") as report:
                self.assertGreaterEqual(len(report), 3)
                self.assertIn("Reconciliation and sources", "".join(p.get_text() for p in report))
            deck = Presentation(path / "BOOKRUNNER_Pitchbook.pptx")
            self.assertEqual(len(deck.slides), 15)
            for slide in deck.slides:
                self.assertTrue(all(s.left + s.width <= deck.slide_width and
                                    s.top + s.height <= deck.slide_height for s in slide.shapes))

    def test_comparable_cutoff_and_cohort_eligibility(self):
        with TemporaryDirectory() as tmp, closing(build_database()) as db:
            path = Path(tmp) / "comps.csv"
            path.write_text(
                "ticker,valuation_date,period,financial_available,available,ev_usd,revenue_usd,financial_source,ev_source,license_ref\n"
                "GFS,2023-09-14,2023-06-30,2023-08-05,2023-09-15,120,10,fixture,fixture,test\n"
                "ALAB,2023-09-14,2023-06-30,2023-08-05,2023-09-15,120,10,fixture,fixture,test\n"
            )
            self.assertEqual(import_comparables(db, path), 2)
            self.assertEqual(comparables_at(db, "2023-09-14", "2023-09-14"), [])
            rows = comparables_at(db, "2023-09-15", "2023-09-14")
            self.assertEqual([row["ticker"] for row in rows], ["GFS"])
            path.write_text(path.read_text().replace("2023-08-05", "2023-09-15"))
            with self.assertRaises(ValueError):
                import_comparables(db, path)

    def test_all_prospectus_totals_and_availability_dates(self):
        from datetime import date, timedelta
        with closing(build_database()) as db:
            issuers = precedents_at(db, "2024-05-29")
            self.assertEqual(len(issuers), 20)
            for row in issuers:
                with self.subTest(ticker=row["ticker"]):
                    self.assertEqual(row["currency"], "USD")
                    self.assertAlmostEqual(row["base_gross_usd"], row["reported_base_gross"], places=2)
                    previous = date.fromisoformat(row["available"]) - timedelta(days=1)
                    self.assertNotIn(row["ticker"], {p["ticker"] for p in precedents_at(db, previous)})
                    self.assertIn(row["ticker"], {p["ticker"] for p in precedents_at(db, row["available"])})

    def test_demo_runs_with_unusable_historical_database(self):
        from unittest.mock import patch
        with patch.dict("os.environ", {"BOOKRUNNER_DB": "unavailable-test.sqlite"}):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
            self.assertTrue(app.error)
            app.sidebar.toggle[0].set_value(True).run()
            self.assertFalse(app.exception)
            app.sidebar.radio[0].set_value("Investor allocation").run()
            self.assertIn("Synthetic", app.warning[0].value)
            self.assertEqual(set(app.dataframe[0].value["classification"]), {"synthetic"})
            app.sidebar.radio[0].set_value("Aftermarket returns").run()
            self.assertIn("Synthetic closing prices", app.warning[0].value)

    def test_streamlit_all_modules_both_modes(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
        options = app.sidebar.radio[0].options
        self.assertEqual(len(options), 12)
        for synthetic in (False, True):
            app.sidebar.toggle[0].set_value(synthetic).run()
            for module in options:
                with self.subTest(synthetic=synthetic, module=module):
                    app.sidebar.radio[0].set_value(module).run()
                    self.assertFalse(app.exception)
                    self.assertEqual(app.header[0].value, module)
                    if module == "Scenario analysis" or (synthetic and module in {"Bookbuilding", "Aftermarket returns"}):
                        self.assertEqual(len(app.get("vega_lite_chart")), 1)

