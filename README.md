# DairyIQ · Demand forecasting and inventory planning

**Naadul Milk | IIT Madras Business Data Management capstone | Aman Kumar Rawat**

Which products drive sales, and how much extra stock would have covered short-term fluctuations? DairyIQ combines a reproducible workbook audit with an interactive planning dashboard built with Python, pandas, NumPy and FastAPI.

[Academic report](Final%20Submission.pdf) · [Viva slides](Viva_23f2001035.pdf) · [Aggregate audit](web/verified.json) · [Original project description](docs/original.md)

![Naadul Milk workbook audit and simulated coverage](docs/case.png)

## Findings from the original workbook

From 1 April through 30 May 2025, Sheet1 recorded **₹1,70,04,546.09** across **848 sales lines** and **33 products**. Each amount reconciled with quantity × price within ₹0.01. The three largest products were Full Cream Milk 1000 ml, Full Cream Milk 500 ml and Tea Special Milk 1000 ml.

| Revenue class | Products | Recorded sales | Revenue share |
| --- | ---: | ---: | ---: |
| A | 3 | ₹1,12,13,965.41 | 65.95% |
| B | 2 | ₹32,93,164.90 | 19.37% |
| C | 28 | ₹24,97,415.78 | 14.69% |

Shares are rounded independently. Quantities stay separate for crates, pieces and kilograms, producing **41 product–unit series**. No records appear on 6, 16 or 26 May. Those dates remain unknown. Sheet2 contains reference rates and margin scenarios and is excluded from recorded sales.

### What the backtest supports

For a two-day lead time and a 90% coverage target, forecasts alone covered **379/451** overlapping holdout windows (84.04%). Adding the estimated safety stock covered **432/451** (95.79%). Each window compares a proposed supply level with subsequent recorded sales. The simulation assumes no carryover and does not model expiry, costs or unmet demand.

**Interpret with caution.** Eighteen series had zero total sales in the eligible test windows. This makes coverage easier and prevents a meaningful percentage error for those series. The remaining 23 series had high median errors. Check fast-moving products individually before adopting a policy.

| Forecast | Median holdout WAPE across 23 series |
| --- | ---: |
| Recent 14-day mean | 98.611% |
| Same days last week | 98.718% |
| Two-week weekday mean | 100.000% |
| Exponential smoothing | 103.496% |

There is no measured stockout reduction, forecast improvement against a historical company forecast, waste saving or profit uplift in these inputs. The original academic recommendations are hypotheses. The simulation measures coverage only.

## Run the dashboard

With Docker Compose installed, run this command from the project root.

```sh
docker compose up --build
```

Open [DairyIQ](http://127.0.0.1:8000) or the [API explorer](http://127.0.0.1:8000/docs). Stop with `docker compose down`. The service binds to loopback. The image runs tests during build and serves the dashboard as a non-root user.

The **Case study** always shows the checked-in aggregate audit. **Sales**, **Forecast**, **Inventory** and **Customers** start with deterministic fictional data. Change the SKU, lead time and target coverage to see how the reorder point moves. No API keys are required.

![Interactive forecast comparison using synthetic transactions](docs/forecast.png)

### Run locally with Python 3.12

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python -m uvicorn app:app
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

### Reproduce the audit with authorized data

The final submission links to salesnaadul.xlsx under “Reference Dataset”. Keep private inputs outside the repository. The precomputed audit contains only aggregates.

```sh
python audit.py /path/to/salesnaadul.xlsx
SALES_FILE=/path/to/salesnaadul.xlsx python -m uvicorn app:app
```

In PowerShell, set `$env:SALES_FILE = 'C:\private\salesnaadul.xlsx'` before starting Uvicorn. For Docker, mount the workbook read-only at /data/sales.xlsx and set SALES_FILE to that path. Restart after changing inputs. Keep the unauthenticated service local.

| Source | Required fields | Optional fields |
| --- | --- | --- |
| Sheet1 or UTF-8 CSV | Date, Item, Quantity, Unit, Price, Amount | Customer, LineID |
| Operations CSV | Period, Orders, Stockouts, Produced, Waste | |

Use ISO dates and positive numeric sales. Remove returns separately. The cleaner trims labels, drops blank rows, rejects inconsistent amounts and de-duplicates identical LineIDs. Without LineID, identical rows are counted and retained because two sales may look alike.

To measure operational changes, run `python audit.py sales.xlsx operations.csv`. Use comparable **before** and **after** periods, count orders affected by stockouts once each, and express production and waste in the same units. The audit compares aggregate rates in percentage points. A before/after difference alone cannot identify causality.

## How planning works

1. **Explore sales.** Inspect daily revenue, missing dates, product shares and active selling days. On recorded dates, an absent SKU contributes zero sales. This assumes the ledger is complete on those dates.
2. **Segment buyers.** Supply a complete pseudonymous Customer column. More than 14 days since last purchase means inactive. Remaining customers split into single-day buyers, repeat buyers in the top spending quartile and other repeat buyers. The original workbook lacks buyer identifiers.
3. **Classify inventory.** Rank products by descending revenue and use cumulative cutoffs of 70% and 90%, keeping the leader in A. Within each unit, classify daily population standard deviation divided by mean as X (≤0.5), Y (≤1) or Z (>1).
4. **Backtest.** After 14 calendar days, advance one day at a time. Forecast the next 1–3 days from earlier observations only. Skip incomplete target windows. Missing seasonal lags fall back to the recent observed mean when no matching weekday is available. Smoothing uses α = 0.35. Use at least seven validation and four test windows.
5. **Select and assess.** Minimize validation mean absolute error per series before the final 14 calendar days. Exclude windows straddling the split. Refresh each model with available past observations at each test origin. Report holdout MAE, root mean squared error and weighted absolute percentage error (sum of absolute errors divided by total actual sales).
6. **Plan stock.** Estimate a nonnegative buffer from the selected model's validation errors (actual minus forecast). The empirical target quantile minimizes asymmetric absolute loss under the target's implied shortage/excess weighting. Round forecast plus buffer up to the next whole unit. Review when on-hand plus inbound minus committed inventory falls to this point. Check freshness and capacity manually. Coverage targets are estimates.

## API and checks

- [GET /health](http://127.0.0.1:8000/health) checks service availability.
- [GET /api/plan?lead=2&service=90](http://127.0.0.1:8000/api/plan?lead=2&service=90) returns the data source flag, daily series, segmentation, model scores and stock policy. Lead time accepts 1–3 days and service accepts 50–99%.
- [GET /verified.json](http://127.0.0.1:8000/verified.json) returns the fixed case study summary.
- [Automated checks](.github/workflows/checks.yml) exercise preprocessing, time splits, API validation, Docker Compose and browser controls. The browser job captures both screenshots using Chrome on Ubuntu.
