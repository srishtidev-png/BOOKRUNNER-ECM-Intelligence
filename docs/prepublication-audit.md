# BOOKRUNNER pre-publication audit

**Disposition** · Local verification complete for the financial engine and generated research files. Publication remains pending explicit authorization and verification of the portfolio’s GitHub account.

## Independent Arm reconciliation

| Measure | Evidence and computation | Result |
| --- | --- | ---: |
| Offer price | Pricing release and final prospectus | $51.00 per ADS |
| Base offering | Pricing release and prospectus cover | 95,500,000 ADS |
| Base gross | 95,500,000 × $51.00 | $4,870,500,000 |
| Full seller greenshoe | 18 September issuer close release and FY2024 20-F | 7,000,000 ADS |
| Incremental seller gross | 7,000,000 × $51.00 | $357,000,000 |
| Closed ADSs | Base plus shoe, independently confirmed in both close disclosures | 102,500,000 ADS |
| Gross seller proceeds | 102,500,000 × $51.00, independently reported in Form 20-F Item 14 | $5,227,500,000 |
| Gross issuer sale proceeds | Seller supplied all ADSs, including the shoe | $0 |
| Underwriting spread | $1.02 ÷ $51.00 | 2.00% |
| Gross underwriting discount | 102,500,000 × $1.02 | $104,550,000 |
| Seller net before other expenses | Gross seller proceeds less underwriting discount | $5,122,950,000 |
| Ownership dilution from award settlement | 820,856 ÷ 1,026,054,856 pro forma ordinary shares | 0.0800% |

The $0 figure concerns sale proceeds. Arm separately reported approximately $84 million of IPO expenses in Item 14. The prospectus share count includes expected award issuance. Distributed ADS relative to pro forma capital measures offering size. Effective float remains subject to holder restrictions. [Pricing release](https://newsroom.arm.com/news/arm-announces-pricing-of-initial-public-offering) · [Final prospectus](https://www.sec.gov/Archives/edgar/data/1973239/000119312523235320/d550931d424b4.htm) · [Closing release](https://newsroom.arm.com/news/arm-announces-closing-of-initial-public-offering) · [FY2024 Form 20-F, Item 14](https://www.sec.gov/Archives/edgar/data/1973239/000197323924000012/arm-20240331.htm)

## Financial methods and fixes

- **DCF and equity bridge.** Checked a perpetual level-cash-flow case against a closed-form result, checked the historical liquid-assets bridge, and verified Excel recalculation. Under the shipped assumptions the Arm DCF produces $17.6351 billion EV, adds $2.049 billion of disclosed June cash and short-term investments, and yields $19.6841 billion equity value or $19.18 per ADS. Debt and other equity bridge adjustments are explicit assumptions. Missing historical cash inputs can no longer become silent zeroes.
- **WACC.** The original model offered only an assumed WACC. The dashboard and workbook now also compute WACC from assumed market-value funding weights and an after-tax cost of debt. A 50 bp minimum terminal spread guards against unstable terminal values. The default direct WACC assumption remains 9.5%.
- **Underwriting and dilution.** Added independent issuer-proceeds and base seller-proceeds checks. Gross and net sales appear separately. Whole-unit quantities, available seller shares and shoe bounds are enforced. Award issuance and primary ADS issuance contribute to ownership dilution. Secondary distribution affects ownership composition.
- **Bookbuilding and allocations.** Limit-price filtering and largest-remainder allocation reconcile to the lesser of eligible demand or base supply. Bids require unique nonempty account IDs, positive whole quantities and finite positive prices. Allocation ties are stable by account ID. The dashboard labels synthetic input and output rows directly. The Excel, PDF and pitchbook identify orders, allocations and demo closing prices as synthetic; those artifacts include no bid-level or quote data.
- **Monte Carlo.** Two full seed-20230913 runs produced identical sequences of 20,000 finite observations. The shipped Arm assumptions produce $9.35, $18.91 and $46.26 per ADS at the 5th percentile, median and 95th percentile. These are simulated DCF outcomes. Numeric histogram bins replaced categorical interval labels.
- **Provenance.** Removed duplicated numeric prose from report and pitchbook generators where sourced or calculated values are available. Replaced test-price “clearing price” language, distinguished prospectus pro forma shares from realized shares, and hid private license references in dashboard grids.

## Twenty SEC prospectus records

Offering date below means the date printed on the final prospectus. The availability filter uses the SEC **filing date**. All monetary values are USD. Base units and reported gross exclude the underwriter option and concurrent private placements. The workbook and tests reconcile price × base units to each cover’s total.

| Ticker | Prospectus date | SEC filed | USD price | Base units | Reported gross USD | Sources |
| --- | --- | --- | ---: | ---: | ---: | --- |
| ARM | 2023-09-13 | 2023-09-14 | 51 per ADS | 95,500,000 | 4,870,500,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1973239/000119312523235320/d550931d424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1973239/000119312523235320/0001193125-23-235320-index.htm) |
| ALAB | 2024-03-19 | 2024-03-21 | 36 per share | 19,800,000 | 712,800,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1736297/000119312524073873/d285484d424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1736297/000119312524073873/0001193125-24-073873-index.htm) |
| CRDO | 2022-01-26 | 2022-01-27 | 10 per share | 20,000,000 | 200,000,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1807794/000162828022001369/credotechnologygroup424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1807794/000162828022001369/0001628280-22-001369-index.html) |
| GFS | 2021-10-27 | 2021-10-29 | 47 per share | 55,000,000 | 2,585,000,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1709048/000119312521313344/d192411d424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1709048/000119312521313344/0001193125-21-313344-index.htm) |
| MBLY | 2022-10-25 | 2022-10-27 | 21 per share | 41,000,000 | 861,000,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1910139/000110465922112004/tm227410-23_424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1910139/000110465922112004/0001104659-22-112004-index.htm) |
| SITM | 2019-11-20 | 2019-11-21 | 13 per share | 4,300,000 | 55,900,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1451809/000119312519297662/d701682d424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1451809/000119312519297662/0001193125-19-297662-index.html) |
| ZM | 2019-04-17 | 2019-04-18 | 36 per share | 20,869,565 | 751,304,340 | [Cover](https://www.sec.gov/Archives/edgar/data/1585521/000119312519110919/d642624d424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1585521/000119312519110919/0001193125-19-110919-index.htm) |
| ABNB | 2020-12-09 | 2020-12-11 | 68 per share | 51,323,531 | 3,490,000,108 | [Cover](https://www.sec.gov/Archives/edgar/data/1559720/000119312520315318/d81668d424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1559720/000119312520315318/0001193125-20-315318-index.htm) |
| DASH | 2020-12-08 | 2020-12-09 | 102 per share | 33,000,000 | 3,366,000,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1792789/000119312520313884/d752207d424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1792789/000119312520313884/0001193125-20-313884-index.htm) |
| CART | 2023-09-18 | 2023-09-20 | 30 per share | 22,000,000 | 660,000,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1579091/000119312523237900/d55348d424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1579091/000119312523237900/0001193125-23-237900-index.htm) |
| KVYO | 2023-09-19 | 2023-09-20 | 30 per share | 19,200,000 | 576,000,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1835830/000162828023032570/klaviyoincfinalprospectus.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1835830/0001628280-23-032570-index.htm) |
| SNOW | 2020-09-15 | 2020-09-16 | 120 per share | 28,000,000 | 3,360,000,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1640147/000162828020013667/snowflake424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1640147/000162828020013667/0001628280-20-013667-index.htm) |
| DDOG | 2019-09-18 | 2019-09-19 | 27 per share | 24,000,000 | 648,000,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1561550/000119312519249577/d745413d424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1561550/000119312519249577/0001193125-19-249577-index.html) |
| GTLB | 2021-10-13 | 2021-10-14 | 77 per share | 10,400,000 | 800,800,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1653482/000162828021020056/gitlab-424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1653482/000162828021020056/0001628280-21-020056-index.htm) |
| IOT | 2021-12-14 | 2021-12-15 | 23 per share | 35,000,000 | 805,000,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1642896/000119312521358031/d261594d424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1642896/000119312521358031/0001193125-21-358031-index.html) |
| CFLT | 2021-06-23 | 2021-06-25 | 36 per share | 23,000,000 | 828,000,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1699838/000119312521199382/d63025d424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1699838/000119312521199382/0001193125-21-199382-index.htm) |
| S | 2021-06-29 | 2021-06-30 | 35 per share | 35,000,000 | 1,225,000,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1583708/000162828021013240/sentineloneinc424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1583708/000162828021013240/0001628280-21-013240-index.html) |
| RBRK | 2024-04-24 | 2024-04-26 | 32 per share | 23,500,000 | 752,000,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1943896/000119312524118478/d359771d424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1943896/000119312524118478/0001193125-24-118478-index.html) |
| RDDT | 2024-03-20 | 2024-03-21 | 34 per share | 22,000,000 | 748,000,000 | [Cover](https://www.sec.gov/Archives/edgar/data/1713445/000162828024012380/reddit-final424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1713445/000162828024012380/0001628280-24-012380-index.html) |
| TOST | 2021-09-21 | 2021-09-22 | 40 per share | 21,739,131 | 869,565,240 | [Cover](https://www.sec.gov/Archives/edgar/data/1650164/000119312521279379/d166297d424b4.htm) · [EDGAR index](https://www.sec.gov/Archives/edgar/data/1650164/000119312521279379/0001193125-21-279379-index.html) |

The previous calendar field admitted five prospectus-derived records before their SEC filing date. Corrected **ABNB**, **ALAB**, **CART**, **CFLT** and **GFS**. Pricing releases may precede filing availability. The separate Arm ledger preserves the September 13 pricing-release terms and gates the final prospectus and exercise confirmation independently. A historical comparable now requires an explicitly recorded financial disclosure date on or before its valuation date as well as an eligible vintage. The cohort remains retrospectively selected and cannot support a historical IPO population claim.

## Portability and data rights

- The public file set ships with extracted SEC filing facts, source links and deterministic synthetic inputs. No vendor price feed, licensed comparable export, issuer artwork, investor book or credential is included. The SEC permits reuse of public EDGAR filing content. Operator rights to store or display private feeds depend on their own licenses. The importer records provenance and cannot verify entitlement automatically. [SEC Webmaster FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions)
- Removed stray slide renders from the project root. Scanned public source and release files for local home paths and common credential patterns. Expanded ignore rules for environments, credentials, private keys, local databases, rendered QA files and licensed imports. Set exported artifact metadata to BOOKRUNNER. No API keys or machine-specific absolute paths are required.
- Added a schema version check, read-only dashboard access to persisted databases, atomic imports, pinned direct dependencies, restricted workflow token permissions, disabled checkout credential persistence, and added a Docker build and health smoke job. Existing pre-audit SQLite files require reseeding and re-import. Transitive packages and the Docker base image are resolved at build time. [GitHub Actions security guidance](https://docs.github.com/en/actions/reference/security/secure-use)
- Historical data remain day-level, rather than intraday. Public historical aftermarket and comparable trading views remain empty until licensed inputs are supplied. The DCF uses modeled operating margins and reinvestment, an assumed terminal growth rate, and a liquid-assets proxy before debt and other adjustments. No actual allocation is known.

## Final verification

| Check | Actual result |
| --- | --- |
| Fresh Windows Python 3.12.10 installation of pinned dependencies | 18 tests passed in 7.065 seconds. The staged project used no private database and built all three exports. |
| Financial CLI | 8 Arm checks passed. Decimal cross-check reproduced the underwriting and proceeds bridge. |
| Excel | Native Excel recalculated a growth change from $19.18 to $22.92 per ADS and blanked invalid WACC output. Weighted assumptions produced 9.51% WACC. All 8 Arm checks and all 20 prospectus gross checks passed in Excel. |
| Streamlit | All 12 modules exercised in both modes. Demo initialized with an unusable historical database. Chart rendering assertions passed for scenario analysis, synthetic demand and synthetic aftermarket. |
| Chrome | Scenario chart exercised at 1,440 px and 390 px with external HTTPS blocked. No document-level horizontal overflow. The histogram bars and numeric axis were inspected after correction. |
| Research exports | All 3 report pages and all 15 PowerPoint slides rendered and reviewed. Office XML and PDF text and metadata scan found no personal paths or credential patterns. |
| Dependencies and deployment | `pip check` reported no broken requirements. Docker was unavailable locally. Ubuntu and the configured GitHub Actions jobs were reviewed statically and remain unexecuted. |

No GitHub repository was created or published during this audit.

