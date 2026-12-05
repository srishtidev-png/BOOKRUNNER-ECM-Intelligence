"""Build the offline formula model with cached, independently computed values."""
from xlsxwriter import Workbook

from .engine import Drivers, cash_proxy, dcf, reconcile


def create_workbook(path, facts, offer, source_rows, cohort):
    drivers = Drivers(net_cash=cash_proxy(facts))
    shoe = facts["shoe_exercised"]
    outputs = offer.calculate(shoe)
    shares = outputs["Post-offer ordinary shares"]
    valuation = dcf(facts["fy23_revenue"], shares, facts["china_exposure"], drivers)
    with Workbook(str(path)) as wb:
        wb.set_properties({"title": "Arm Holdings IPO | ECM model", "author": "BOOKRUNNER"})
        cover, assumptions, build, actuals, precedents, audit = (
            wb.add_worksheet(name) for name in ("Cover", "Assumptions", "Build", "Actuals", "Precedents", "Audit")
        )
        header = wb.add_format({"bg_color": "#10233E", "font_color": "#FFFFFF", "bold": True, "font_size": 14})
        value = wb.add_format({"num_format": "#,##0.00;(#,##0.00);–"})
        percent = wb.add_format({"num_format": "0.0%"})
        input_pct = wb.add_format({"num_format": "0.0%", "font_color": "#164B9B", "bg_color": "#FFF4DB"})
        input_num = wb.add_format({"num_format": "#,##0.00", "font_color": "#164B9B", "bg_color": "#FFF4DB"})
        for sheet in (cover, assumptions, build, actuals, audit):
            sheet.set_column("A:A", 2)
            sheet.set_column("B:B", 45)
            sheet.set_column("C:G", 22)
            sheet.hide_gridlines(2)
            sheet.freeze_panes(4, 2)
            sheet.set_tab_color("#977841")
            sheet.merge_range("B2:G2", f"BOOKRUNNER  /  {sheet.name}", header)
        cover.activate()
        cover.write("B4", "Arm Holdings plc | September 2023 offering")
        cover.write("B5", "Information cutoff: 29 May 2024, end of day")
        cover.write("B6", "USD actual amounts · per ADS valuation unless stated")
        cover.write("B7", "Edit blue cells on Assumptions to update the forecast.")
        cover.write("B14", "Historical transaction inputs · derived outputs · assumed valuation")
        cover.write("B15", "Synthetic investor orders, allocations and simulated market prices are available in the dashboard demo only.")
        actuals.set_column("D:E", 34)
        actuals.set_column("F:F", 58)
        actuals.write_row("B4", ["Source metric", "Historical value", "Unit", "Available", "Section", "Filing URL"], header)
        lookup = {}
        for row, fact in enumerate(source_rows, 4):
            key = fact["metric"]
            lookup[key] = f"Actuals!C{row + 1}"
            actuals.write(row, 1, key)
            actuals.write_number(row, 2, fact["value"], value)
            actuals.write_row(row, 3, [fact["unit"], fact["available"], fact["section"], fact["url"]])
        precedents.set_column("B:B", 12)
        precedents.set_column("C:C", 30)
        precedents.set_column("D:D", 26)
        precedents.set_column("H:I", 24)
        precedents.set_column("J:M", 21)
        precedents.write_row("B4", ["Ticker", "Issuer", "Segment", "SEC filed",
                                   "USD per unit", "Base units", "Base gross USD", "Source",
                                   "Prospectus dated", "Security unit", "Reported gross USD", "Reconciles"], header)
        for row, issuer in enumerate(cohort, 4):
            precedents.write_row(row, 1, [issuer[k] for k in ("ticker", "name", "segment", "available", "price", "base_units")])
            precedents.write_formula(row, 7, f"=F{row+1}*G{row+1}", value, issuer["price"] * issuer["base_units"])
            precedents.write_url(row, 8, issuer["prospectus"], string="SEC prospectus")
            precedents.write_row(row, 9, [issuer["prospectus_date"], issuer["security_unit"]])
            precedents.write_number(row, 11, issuer["reported_base_gross"], value)
            matches = abs(issuer["price"] * issuer["base_units"] - issuer["reported_base_gross"]) < .01
            precedents.write_formula(row, 12, f"=ABS(H{row+1}-L{row+1})<0.01", None, matches)
        precedents.autofilter(3, 1, 3 + len(cohort), 12)
        assumptions.write_row("B4", ["Assumed driver", "Editable value"], header)
        for row, (key, val) in enumerate(vars(drivers).items(), 4):
            assumptions.write(row, 1, key.replace("_", " ").title())
            if key == "net_cash":
                assumptions.write(row, 1, "Equity bridge adjustment (USD)")
                assumptions.write_number(row, 2, 0, input_num)
            else:
                assumptions.write_number(row, 2, val, input_pct)
        assumptions.write("B14", "WACC method")
        assumptions.write("C14", "Direct")
        assumptions.data_validation("C14", {"validate": "list", "source": ["Direct", "Weighted"]})
        for row, label, driver in [(15, "Assumed cost of equity", .105), (16, "Assumed pre-tax cost of debt", .05),
                                   (17, "Assumed debt / total market-value capital", .15)]:
            assumptions.write(f"B{row}", label)
            assumptions.write_number(f"C{row}", driver, input_pct)
            assumptions.data_validation(f"C{row}", {"validate": "decimal", "criteria": "between", "minimum": 0, "maximum": 1})
        assumptions.write("B18", "Active WACC")
        assumptions.write_formula("C18", '=IF(C14="Weighted",(1-C17)*C15+C17*C16*(1-C7),C9)', percent, drivers.wacc)
        assumptions.write("B20", "WACC must exceed terminal growth by at least 50 bp.")
        assumptions.write("B21", "Permanent concentration haircut applies to starting sales.")
        build.write_row("B4", ["Transaction bridge", "Value"], header)
        a = lookup
        transaction = [
            ("Offer price per ADS", f"={a['offer_price']}", offer.price),
            ("Base ADS", f"={a['base_ads']}", offer.base),
            ("Shoe exercised", f"={a['shoe_exercised']}", shoe),
            ("Total ADS", "=SUM(C6:C7)", outputs["ADS sold"]),
            ("Primary ADS", f"={a['primary_ads']}", offer.primary),
            ("Secondary ADS", "=C8-C9", outputs["Secondary ADS"]),
            ("Gross proceeds", "=C8*C5", outputs["Gross proceeds"]),
            ("Discount per ADS", f"={a['spread_per_ads']}", offer.spread),
            ("Total underwriting fee", "=C8*C12", outputs["Underwriting fee"]),
            ("Issuer net before other expenses", "=C9*(C5-C12)", outputs["Issuer net before other expenses"]),
            ("Seller net before other expenses", "=C10*(C5-C12)", outputs["Seller net before other expenses"]),
            ("Opening ordinary shares", f"={a['opening_shares']}", offer.opening),
            ("Award ordinary shares", f"={a['award_shares']}", offer.awards),
            ("Post-offer shares", f"=SUM(C16:C17)+C9*{a['ads_ratio']}", shares),
            ("Offer equity value", f"=C18*C5/{a['ads_ratio']}", outputs["Offer equity value"]),
            ("Existing-holder ownership dilution", "=1-C16/C18", outputs["Legacy holders ownership dilution"]),
        ]
        for row, (label, formula, cached) in enumerate(transaction, 4):
            build.write(row, 1, label)
            build.write_formula(row, 2, formula, percent if row == 19 else value, cached)
        build.write_row("B22", ["Forecast year", 1, 2, 3, 4, 5], header)
        for index, forecast in enumerate(valuation["forecast"]):
            col = chr(ord("C") + index)
            prior = f"{chr(ord(col) - 1)}23" if index else f"{a['fy23_revenue']}*(1-{a['china_exposure']}*Assumptions!C12)"
            for row, (label, formula, key) in enumerate([
                ("Revenue", f"={prior}*(1+Assumptions!$C$5)", "revenue"),
                ("EBIT", f"={col}23*Assumptions!$C$6", "ebit"),
                ("NOPAT", f"={col}24*(1-Assumptions!$C$7)", "nopat"),
                ("Unlevered free cash flow", f"={col}25-{col}23*Assumptions!$C$8", "fcf"),
                ("Present value of free cash flow", f"={col}26/(1+Assumptions!$C$18)^{col}22", "pv"),
            ], 22):
                build.write(row, 1, label)
                build.write_formula(row, index + 2, formula, value, forecast[key])
        for row, label, formula, cached in [
            (29, "Present value of terminal value", '=IF(AND(Assumptions!C18-Assumptions!C10>=0.005-1E-12,Assumptions!C10>=0,Assumptions!C18<=1),G26*(1+Assumptions!C10)/(Assumptions!C18-Assumptions!C10)/(1+Assumptions!C18)^G22,"")', valuation["terminal_pv"]),
            (30, "Enterprise value", '=IF(ISNUMBER(C29),SUM(C27:G27,C29),"")', valuation["ev"]),
            (31, "Equity value", '=IF(ISNUMBER(C30),C30+C36,"")', valuation["equity"]),
            (32, "DCF value per ADS", f'=IF(ISNUMBER(C31),C31/C18*{a["ads_ratio"]},"")', valuation["per_share"] * offer.ratio),
            (34, "Disclosed cash and short-term investments", f'={a["cash_and_equivalents"]}+{a["short_term_investments"]}', drivers.net_cash),
            (35, "Assumed debt and other bridge adjustments", "=Assumptions!C11", 0),
            (36, "Total equity bridge", "=SUM(C34:C35)", drivers.net_cash),
        ]:
            build.write(f"B{row}", label)
            build.write_formula(f"C{row}", formula, value, cached)
        for row, build_row, cached in [(9, 11, outputs["Gross proceeds"]), (10, 13, outputs["Underwriting fee"]),
                                       (11, 19, outputs["Offer equity value"]), (12, 32, valuation["per_share"] * offer.ratio)]:
            label = {9:"Gross proceeds", 10:"Gross underwriting fee", 11:"Offer equity value", 12:"Illustrative DCF per ADS"}[row]
            cover.write(f"B{row}", label)
            formula = f"=Build!C{build_row}" if row != 12 else '=IF(ISNUMBER(Build!C32),Build!C32,"")'
            cover.write_formula(f"C{row}", formula, value, cached)
        audit.write_row("B4", ["Reconciliation", "Pass"], header)
        formulas = [
            f"ABS(Build!C6*Build!C5-{a['reported_base_gross']})<0.01",
            f"ABS(Build!C6*Build!C12-{a['reported_base_fee']})<0.01",
            f"Build!C18={a['reported_post_shares']}",
            "ABS(Build!C11-SUM(Build!C13:C15))<0.01",
            f"Build!C8={a['closed_ads']}",
            f"ABS(Build!C11-{a['reported_closed_gross']})<0.01",
            f"ABS(Build!C9*Build!C5-{a['reported_issuer_proceeds']})<0.01",
            f"ABS((Build!C6-Build!C9)*(Build!C5-Build!C12)-{a['reported_base_seller_net']})<0.01",
        ]
        for row, ((label, passed), formula) in enumerate(zip(reconcile(offer, facts).items(), formulas, strict=True), 4):
            audit.write(row, 1, label)
            audit.write_formula(row, 2, f"={formula}", None, passed)

