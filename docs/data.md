# Data architecture

The runtime seeds SQLite from three reviewed inputs. `data/sources.json` is the Arm source registry. `data/arm.csv` is the Arm fact ledger with field units, period, source ID and filing section. `data/universe.csv` contains 20 IPO records with a dated prospectus, separate SEC filing date, currency, ADS or share unit, and links to both the final prospectus and the EDGAR index. Multiplying public offer price by public base units reconciles to the reported base gross. Options and concurrent private placements are excluded. The cohort is retrospective and manually selected, so the cutoff is a disclosure filter within this cohort.

The date picker interprets the date as end of day in the source’s reporting context. Historical facts require both period and disclosure availability on or before the cutoff. The final prospectus is dated September 13 and filed September 14. Only the issuer release fields are available in the model on September 13. The actual greenshoe enters on September 18. The independent reported gross proceeds check enters with the FY2024 20-F. This design has day-level precision.

- **Historical** means directly reported in a cited source or provided by the operator from a licensed feed.
- **Derived** means reproducibly calculated from historical values or identified inputs.
- **Assumed** means scenario, DCF or stress input selected by the modeler.
- **Synthetic** means a generated example for offline testing and training.

The underwriting calculation applies the prospectus discount to units sold and reports proceeds before other expenses. Award settlement is modeled independently from primary sales. Distributed ADS equivalent divided by outstanding shares is a transaction-size proxy. Voting rights, lock-ups and holder restrictions affect effective float.

The DCF forecasts five years of operating profit, applies a modeled tax rate and deducts assumed net reinvestment. It discounts free cash flow and Gordon terminal value, then adds the editable net cash bridge. The Monte Carlo draws share a growth and sentiment factor that affects margin and WACC. Growth, margin and the WACC floor are bounded. An assumed 25% shock probability triggers a 15%–55% Arm China revenue haircut. The same Python version, seed and inputs reproduce the draws. The percentiles express modeled sensitivities.

## Operator data imports

Prices must be unadjusted USD closes per ADS or share as appropriate for the ticker. Use market session dates from the provider and an availability date when the observation or revision became known. The latest eligible revision wins. Import transactions are atomic and exact duplicate keys raise a database error.

```text
ticker,session,available,close
```

Comparable snapshots require positive USD EV and trailing revenue for the same identified issuer. The trailing revenue must have been disclosed on or before the valuation date. The available field records when that specific snapshot or corrected vintage became available. Select a common valuation date in the dashboard. Include the exact filing reference, market or EV methodology reference and operator entitlement record.

```text
ticker,valuation_date,period,financial_available,available,ev_usd,revenue_usd,financial_source,ev_source,license_ref
```

The source and license references record operator provenance. Confirm you have authorization to store and display values before importing them. Store private exports outside the repository or under ignored `market_private/`.

