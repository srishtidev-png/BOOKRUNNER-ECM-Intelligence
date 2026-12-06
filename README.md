# BOOKRUNNER

BOOKRUNNER is a local IPO and equity capital markets research platform. Arm Holdings’ September 2023 IPO is the detailed case. Nineteen additional technology issuers provide sourced offering-size precedents across semiconductors, enterprise software, marketplaces and internet platforms.

## Run locally

Use Python 3.12. Create a virtual environment and install requirements from the repository root.

```sh
python -m venv .venv
```

Activate it with `.venv\Scripts\Activate.ps1` on Windows PowerShell or `source .venv/bin/activate` on Ubuntu, then run the following commands.

```sh
python -m pip install -r requirements-dev.txt
python -m streamlit run app.py --server.address=127.0.0.1
```

The dashboard defaults to Arm at the September 18 closing cutoff. Use **Offline synthetic demo** for the simulated IPO, bid book, allocations, selected comparables and aftermarket data. Once dependencies are present, the demo runs without a network connection.

## Highlights

- Arm IPO reconciliation across pricing, closing, underwriting economics and proceeds by recipient.
- Twenty sourced technology IPO precedents with separate prospectus and SEC filing dates.
- Twelve dashboard modules and 20,000 deterministic valuation simulations.
- [Formula-driven Excel model](deliverables/BOOKRUNNER_Model.xlsx), [PDF research report](deliverables/BOOKRUNNER_Research.pdf), and [15-slide ECM pitchbook](deliverables/BOOKRUNNER_Pitchbook.pptx).

## Architecture and financial methodology

The SEC and issuer source ledgers in `data/` seed SQLite. Point-in-time queries filter facts using disclosure dates, and the Python engine powers the Streamlit views and research exports. The optional market and comparable imports support dated vintages. Synthetic data is generated separately for offline use.

The DCF discounts five years of unlevered free cash flow and a terminal value. It supports a direct WACC assumption or a capital-weighted calculation. The enterprise-to-equity bridge starts with disclosed liquid assets and includes editable adjustments. Transaction schedules distinguish primary issuance from secondary sales and award issuance. The synthetic allocation model filters price-limited orders and allocates in whole ADSs. See the [full methodology](docs/data.md).

## Screenshots

The scenario view below uses the offline synthetic issuer and simulated valuation results. See also the [mobile view](docs/screenshots/scenario-mobile.png).

![Synthetic scenario dashboard with valuation cases and a Monte Carlo histogram](docs/screenshots/scenario-desktop.png)

## Modules

| Module | Analysis |
| --- | --- |
| Transaction analysis | Gross proceeds, offer equity value, cohort and source reconciliation |
| DCF and comparable valuation | Five-year unlevered forecast and matched-date median EV / revenue |
| Offering structure | Offer price, ADS conversion, base and option |
| Primary and secondary issuance | ADS provenance and proceeds by recipient |
| Underwriting economics | Gross underwriting spread and fee |
| Greenshoe | Confirmed exercise and independently adjustable exercise sensitivity |
| Dilution | Opening to pro forma shares, primary and award issuance, distributed fraction |
| Bookbuilding | Public indications or synthetic limits and demand coverage |
| Investor allocation | Integer pro-rata allocation of eligible synthetic bids |
| Aftermarket returns | Cumulative price return versus offer price |
| Geopolitical risk | Arm China concentration and an assumed persistent loss sensitivity |
| Scenario analysis | Three assumption cases and 20,000 seed-controlled Monte Carlo draws |

## Audit and rebuild

```sh
python -m unittest discover -s tests -v
python -m bookrunner reconcile
python -m bookrunner artifacts
```

The Excel model recalculates transaction, ownership, valuation and audit schedules when inputs change. The PDF and editable 15-slide PowerPoint use the 29 May 2024 disclosure cutoff. The dashboard uses a selectable cutoff. See [data architecture](docs/data.md) and [deployment](docs/deployment.md).

Local Windows validation passed 18 automated tests and eight Arm financial reconciliation checks. Native Excel also reconciled all 20 prospectus records. The release workflow passed the Windows and Ubuntu test jobs, dependency checks, and artifact generation. The Docker job built the image, started the container, and passed the Streamlit health check. [Release CI run](https://github.com/srishtidev-png/BOOKRUNNER-ECM-Intelligence/actions/runs/47528689019) · [Pre-publication audit](docs/prepublication-audit.md)

## Coverage

The precedent cohort records publicly disclosed base deal terms. Comparable trading valuations require an operator-supplied, aligned EV and trailing revenue export. Historical aftermarket returns require licensed closing prices. The repository includes neither feed. Actual account orders and allocations are unavailable in the cited filings. The illustrative DCF uses disclosed June cash and short-term investments as the equity bridge before debt or other adjustments and applies a simple reinvestment-to-revenue ratio. It should be interpreted as a sensitivity model.

