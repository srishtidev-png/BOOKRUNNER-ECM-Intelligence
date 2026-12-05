"""Local report and pitchbook built from one dated research snapshot."""
from contextlib import closing
from pathlib import Path
from statistics import median, quantiles

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .engine import Drivers, Offer, cash_proxy, dcf, monte_carlo, reconcile
from .store import build_database, facts_at
from .workbook import create_workbook

NAVY, GOLD, PAPER = "10233E", "977841", "EEF1F5"
CUTOFF = "2024-05-29"


def deck_blocks(facts, offer):
    base, final = offer.calculate(), offer.calculate(facts["shoe_exercised"])
    post = final["Post-offer ordinary shares"]
    exposure, revenue = facts["china_exposure"], facts["fy23_revenue"]
    drivers = Drivers(net_cash=cash_proxy(facts))
    dcf_value = dcf(revenue, post, exposure, drivers)["per_share"]
    draws = monte_carlo(revenue, post, exposure, drivers)
    p = quantiles(draws, n=100)
    return [
        ("Arm Holdings | IPO case study", f"${offer.price:,.2f} per ADS", "Transaction terms, seller economics and valuation sensitivity.", "Arm pricing announcement and SEC 424B4"),
        ("Seller monetization drove the transaction", f"${final['Seller gross sale proceeds']/1e9:.4f}bn", "Gross seller proceeds at closing. Arm received zero IPO sale proceeds.", "Arm closing announcement and FY2024 Form 20-F"),
        ("Public information arrived in three steps", "13–18 Sep 2023", "Pricing on 13 September, final prospectus filed on 14 September and full exercise announced on 18 September.", "Arm pricing and closing announcements; SEC 424B4"),
        ("The base offering comprised existing shares", f"{offer.base/1e6:.1f}m ADS", "Each ADS represented one ordinary share. The seller supplied the entire base deal.", "SEC 424B4 cover"),
        ("Primary proceeds were zero", f"${final['Issuer gross sale proceeds']:,.0f} to Arm", "Award settlements were expected to issue ordinary shares separately from the sale of ADSs.", "SEC 424B4, The Offering and Use of Proceeds"),
        (f"The gross underwriting spread was {base['Gross spread']:.0%}", f"${base['Underwriting fee']/1e6:.2f}m", f"Gross fee on {offer.base/1e6:.1f} million base ADSs at ${offer.spread:.2f} per ADS. Internal syndicate economics are undisclosed.", "SEC 424B4 cover"),
        (f"The shoe added ${(final['Seller gross sale proceeds']-base['Seller gross sale proceeds'])/1e6:.0f}m of seller gross",
         f"{facts['shoe_exercised']/1e6:.1f}m ADS", f"Full exercise brought total volume to {final['ADS sold']/1e6:.1f} million ADSs and gross underwriting discounts to ${final['Underwriting fee']/1e6:.2f} million.", "Closing announcement; derived using SEC 424B4 terms"),
        ("Awards increased the pro forma share count", f"{offer.awards:,.0f} shares", f"Prospectus pro forma shares were {post:,.0f}. Sold ADSs represented about {final['Distributed ADS equivalent / post shares']:.1%} of pro forma capital.", "SEC 424B4, The Offering; derived"),
        ("The prospectus disclosed indicative interest", f"${facts['indicated_interest']/1e6:.0f}m maximum", "The aggregate cornerstone indication was non-binding. Historical demand curves and bid-level orders are unavailable.", "SEC 424B4 cover and Underwriting"),
        ("Allocation analytics use simulated accounts", "Synthetic demo", "Synthetic investor orders and allocations use price limits and whole-ADS pro-rata allocation. The report contains no actual investor orders.", "BOOKRUNNER offline synthetic demo"),
        ("Offer equity value anchors the underwriting", f"${final['Offer equity value']/1e9:.2f}bn", "Calculated using the offer price and post-offering ordinary shares. The 20-issuer universe is a retrospective research cohort.", "SEC 424B4, The Offering; derived"),
        ("Illustrative DCF is sensitive to assumptions", f"${dcf_value:.2f} / ADS", "Five years at 15% growth and 38% EBIT margin. WACC is 9.5%. The equity bridge uses June liquid assets before adjustments.", "FY2023 revenue and June 2023 liquidity from SEC 424B4; model assumptions"),
        ("Arm China was a material customer", f"{exposure:.0%} of FY2023 sales", f"A 30% assumed haircut to Arm China revenue reduces starting consolidated revenue by {exposure * .30:.1%}.", "SEC 424B4 Risk Factors; assumed shock"),
        ("Simulated outcomes span a wide range", f"${p[4]:.2f}–${p[94]:.2f}", f"5th–95th percentile across 20,000 model draws. Median ${median(draws):.2f} per ADS. Assumed distributions use seed 20230913.", "BOOKRUNNER scenario engine"),
        ("Aftermarket analysis requires entitled prices", "USD price return", "Historical mode requires licensed closing prices. Synthetic closing prices and simulated returns appear only in the offline demo.", "BOOKRUNNER data policy"),
    ]


def create_pitchbook(path, blocks):
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    deck.core_properties.author = "BOOKRUNNER"
    deck.core_properties.last_modified_by = "BOOKRUNNER"
    deck.core_properties.title = "Arm Holdings IPO | ECM pitchbook"
    for index, (title, metric, body, source) in enumerate(blocks, 1):
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = RGBColor.from_string(NAVY)
        rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(.8), Inches(1.17), Inches(1.2), Inches(.045))
        rule.fill.solid()
        rule.fill.fore_color.rgb = RGBColor.from_string("C9AD76")
        rule.line.fill.background()
        for copy, y, height, size, color in [
            ("BOOKRUNNER   /   EQUITY CAPITAL MARKETS", .57, .36, 15, "C9AD76"),
            (title, 1.47, 1.05, 38, "FFFFFF"),
            (metric, 2.71, 1.14, 49, "C9AD76"),
            (body, 4.22, 1.45, 25, "FFFFFF"),
            (f"{source}   |   29 May 2024 cutoff", 6.65, .43, 12, "B9C6D8"),
        ]:
            frame = slide.shapes.add_textbox(Inches(.75), Inches(y), Inches(11.5), Inches(height)).text_frame
            frame.word_wrap = True
            run = frame.paragraphs[0].add_run()
            run.text = copy
            run.font.name = "Arial"
            run.font.size = Pt(size)
            run.font.color.rgb = RGBColor.from_string(color)
        page = slide.shapes.add_textbox(Inches(12), Inches(6.65), Inches(.6), Inches(.35)).text_frame
        run = page.paragraphs[0].add_run()
        run.text = f"{index:02}"
        run.font.size = Pt(12)
        run.font.color.rgb = RGBColor.from_string("C9AD76")
    deck.save(path)


def create_report(path, blocks, checks, sources):
    doc = SimpleDocTemplate(str(path), title="Arm Holdings IPO | ECM Research", author="BOOKRUNNER",
                            leftMargin=54, rightMargin=54, topMargin=60, bottomMargin=52)
    title = ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=30, leading=34, textColor=HexColor("#" + NAVY), spaceAfter=14)
    h2 = ParagraphStyle("heading", fontName="Helvetica-Bold", fontSize=14, leading=17, textColor=HexColor("#" + NAVY), spaceBefore=12, spaceAfter=4)
    body = ParagraphStyle("body", fontName="Helvetica", fontSize=10.5, leading=15, textColor=HexColor("#" + NAVY), spaceAfter=5)
    small = ParagraphStyle("source", parent=body, fontSize=8, leading=10, textColor=HexColor("#58677A"))

    def frame(canvas, template):
        width, height = template.pagesize
        canvas.setFillColor(HexColor("#" + NAVY))
        canvas.rect(0, height - 36, width, 36, fill=1, stroke=0)
        canvas.setFillColor(HexColor("#FFFFFF"))
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawString(54, height - 23, "BOOKRUNNER   /   ECM RESEARCH")
        canvas.setFillColor(HexColor("#" + GOLD))
        canvas.line(54, 42, width - 54, 42)
        canvas.setFont("Helvetica", 9)
        canvas.drawString(54, 28, "ARM HOLDINGS PLC   /   29 MAY 2024 INFORMATION CUTOFF")
        canvas.drawRightString(width - 54, 28, str(template.page))

    story = [Paragraph("Arm Holdings IPO", title),
             Paragraph("September 2023 transaction review and valuation sensitivity", body),
             Spacer(1, .15 * inch)]
    for heading, indexes in [
        ("Transaction and share capital", range(1, 8)),
        ("Valuation, demand and risk", range(8, 15)),
    ]:
        if indexes.start > 1:
            story.extend([PageBreak(), Paragraph(heading, title)])
        for i in indexes:
            name, metric, detail, source = blocks[i]
            story.extend([Paragraph(name, h2), Paragraph(f"<b>{metric}</b> · {detail}", body), Paragraph(source, small)])
    story.extend([PageBreak(), Paragraph("Reconciliation and sources", title)])
    grid = Table([["Check", "Result"], *[(k, "PASS" if v else "FAIL") for k, v in checks.items()]],
                 colWidths=[370, 70])
    grid.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), HexColor("#" + NAVY)),
                              ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#FFFFFF")),
                              ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#" + PAPER), HexColor("#FFFFFF")]),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    story.append(grid)
    story.append(Paragraph("Method and limitations", h2))
    story.append(Paragraph("Historical facts use day-level public availability. Scenario and DCF outputs derive from explicit assumptions. "
                           "The retrospective cohort mixes sectors and IPO dates. Historical multiples require aligned sourced financials and market values. "
                           "Aftermarket price returns require a licensed price input. Simulated orders and allocations belong to the offline demo.", body))
    for source in sources:
        story.append(Paragraph(f'<link href="{source["url"]}">{source["id"]} · {source["kind"]} · {source["available"]}</link>', small))
    doc.build(story, onFirstPage=frame, onLaterPages=frame)


def build_outputs(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    with closing(build_database()) as db:
        rows = [dict(r) for r in facts_at(db, CUTOFF)]
        sources = [dict(r) for r in db.execute("SELECT * FROM source ORDER BY available")]
        cohort = [dict(r) for r in db.execute("SELECT * FROM issuer WHERE available<=? ORDER BY ticker", (CUTOFF,))]
    facts = {row["metric"]: row["value"] for row in rows}
    offer = Offer.from_facts(facts)
    checks = reconcile(offer, facts)
    if not all(checks.values()):
        raise RuntimeError(f"Financial reconciliation failed: {checks}")
    blocks = deck_blocks(facts, offer)
    create_workbook(directory / "BOOKRUNNER_Model.xlsx", facts, offer, rows, cohort)
    create_report(directory / "BOOKRUNNER_Research.pdf", blocks, checks, sources)
    create_pitchbook(directory / "BOOKRUNNER_Pitchbook.pptx", blocks)

