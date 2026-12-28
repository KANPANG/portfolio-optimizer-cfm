# Portfolio Lab

[![Portfolio Lab checks](https://github.com/KANPANG/portfolio-optimizer-cfm/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/KANPANG/portfolio-optimizer-cfm/actions/workflows/tests.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-386787)
![FastAPI](https://img.shields.io/badge/FastAPI-16766D)
![SciPy](https://img.shields.io/badge/SciPy-386787)
![JavaScript](https://img.shields.io/badge/JavaScript-70553B)
![Docker](https://img.shields.io/badge/Docker-386787)

**Which stocks explain the return gap between two strategies?** Portfolio Lab builds three portfolios from the same pool of up to 30 US and Canadian stocks. It tracks each portfolio in Canadian dollars and breaks down the difference in gains by stock and trading fees.

[Run locally](#try-it-locally) · [Python optimizer](backend/optimizer.py) · [Backtest](backend/backtesting.py) · [Strategy comparison](web/compare.js) · [Tests](#tests)

![Three strategies starting with CAD 10,000 from October 2025 through September 2026. Minimum volatility finishes highest, followed by maximum Sharpe and maximum return.](docs/strategy-comparison.webp)

In this run, minimum volatility finished **CAD 2,422.18** ahead of maximum return. Under **What drove the difference?**, select those two strategies to see how each holding widened or narrowed the gap. The bundled demo uses simulated prices and gives different results.

## Project origin

Portfolio Lab grew out of a team robo-advising assignment in CFM 101 at the University of Waterloo. The original team developed the course project together. Chloe Pang continued the work in this separate repository, adding an interactive dashboard, historical backtesting, stock-level performance attribution, Monte Carlo simulation and stress testing.

## Try it locally

Use Python 3.12 and run these commands from the folder containing this README.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python launch.py
```

On Windows, use `py -3.12 -m venv .venv` and replace `.venv/bin/python` with `.venv\Scripts\python.exe`. The launcher opens an available loopback port. To skip opening a browser, pass `--no-browser`. Stop with Ctrl+C.

Choose the $10,000 example for a walkthrough using simulated prices. For historical analysis, enter the simulator, select up to 30 candidates and click **Run analysis**. Check the training and test dates first. **Compare all strategies** runs all three optimizations. Select a strategy to inspect the holdings.

## What to explore

- Browse the industry heatmap or search for an additional US or Canadian listing. The map uses unadjusted closing prices and may be delayed.
- Compare minimum volatility, maximum Sharpe and maximum estimated return with per-stock, sector and holding-count limits.
- Compare the selected schedule against an equal split and Canadian-listed ETF proxies for US and Canadian equities. Inspect stock-level gain differences and trading fees.
- Inspect volatility, drawdown, Sharpe, downside risk, correlations and the estimated efficient frontier.
- Set a horizon and target for 10,000 bootstrap paths. Apply sector shocks or replay the 2008, 2020 or 2022 windows. Export the eight-page PDF for the selected strategy.

## Walk-forward comparison

Choose **Rebalancing frequency** and click **Run analysis**. **Performance** shows the selected schedule, its benchmarks and a **Rebalancing comparison**. **Holdings** shows closing balances, historical allocations, orders and turnover. The API at `/api/walk-forward` accepts the same inputs as `/api/analyze`. [The rolling engine](backend/walk_forward.py) screens once and uses shared adjusted CAD closes across all eligible stocks. The training and test boundaries move together in calendar months. Every fit excludes the execution close. Buy & Hold, monthly, quarterly, semiannual and Smart schedules start with identical weights. The equal-weight benchmark holds the initial stocks. The frontier, correlation matrix and stress tests use the opening stock selection.

Each changed stock incurs a flat fee on each trading date, including initial buys and later sales. Turnover sums half the absolute weight changes after entry. The separate JSON download includes parameters, daily balances and trade history. The PDF covers the selected schedule. In the analysis JSON, costs and weights describe entry, transaction_cost sums all fees, and events contain subsequent trades as well as entry. The test is limited to ten years and the full history to twenty. The simulated preset lacks individual histories and cannot be refitted.

### Smart Rebalancing

Select **Smart Rebalancing** and open **Smart rules**. Every month the model refits the target. It checks whether any stock differs from target by at least 3 percentage points or a stock or sector exceeds its cap. The default minimum order is CAD 100 and one-way turnover is limited to 20% per review. Entry uses the original optimizer. The trade ledger includes skipped reviews and unresolved breaches.

[The mixed-integer model](backend/smart.py) minimizes half the absolute dollar gaps to the new target plus a configurable multiple of order fees (default 1×). Actual fees are charged once even if the penalty is zero. Orders must be self-financing and satisfy the allocation, sector and holding-count limits. Orders have a one-cent floor. Infeasible reviews, solver limits and failed verification keep the prior shares. Check **Holdings → Trade history** for details. We assume sizing and execution at the same close, which may be optimistic. Exposure can drift between reviews. No improvement in returns or fees is guaranteed.

## How the calculation works

The screening step checks data availability, liquidity and currency. Prices are adjusted for corporate actions and USD series are converted to CAD. The optimizer estimates annual arithmetic returns and covariance from daily training observations using 252 trading days per year. It selects a subset and solves for constrained weights. Subset selection can miss the global optimum.

### How the optimizer chooses weights

For each selected set of stocks, the [Python optimizer](backend/optimizer.py) fits weights under the stock and sector limits. Each strategy uses a different objective.

| Strategy | Training objective | SciPy solver |
| --- | --- | --- |
| Minimum volatility | Minimize portfolio variance | SLSQP |
| Maximum Sharpe | Maximize expected return above the risk-free rate divided by portfolio volatility | SLSQP |
| Maximum return | Maximize the weighted sum of estimated returns | HiGHS linear programming |

### How the backtest measures performance

The backtest buys fractional positions at the first shared close after deducting initial trade fees. Buy & Hold keeps those shares. Other schedules refit on earlier prices and trade at the first shared close on or after the scheduled date, before the final close. End dates are excluded. No taxes, spreads, slippage or exit charges are included. Strategy objectives describe the training period. Out-of-sample rankings may differ.

### Simulation and stress tests

The simulation deducts entry fees once and resamples daily portfolio returns net of later trading fees independently with replacement, 21 draws per month. A short window may omit severe market regimes. Stress tests apply changes to the initial allocation after fees. Historical replay compares two closes using later-selected positions. Missing prices suppress portfolio totals. Current sectors and the candidate list can introduce survivorship bias. All scenarios are educational.

## Architecture

- `launch.py` starts a desktop instance. `backend/server.py` serves the API and static files from one FastAPI process.
- `backend/main.py` validates analysis parameters. The separate screening, market data, optimization, backtesting, benchmarking, risk and stress modules implement the model.
- `web/` contains the HTML, styles, local artwork, Cormorant font and JavaScript. The scripts load in order and share browser globals. No frontend build is required.
- `/api/docs` documents the mounted analytics API. `/health` reports the storage mode. Market access is separate from the health check.

### Saved portfolios

Desktop mode reuses `~/.portfolio-lab/portfolios.sqlite3`. Hosted mode disables the shared SQLite route and saves settings in the visitor's browser under the site's origin. Requests for validation and analysis still reach the server. Anyone sharing that browser profile can see saved settings. Export JSON before clearing site data. Loading restores inputs and requires a new analysis. Simulation settings and stress results are session data.

## Tests

```sh
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python tests/check_api.py
.venv/bin/python tests/check_server.py
.venv/bin/python -m playwright install chromium
.venv/bin/python tests/check_browser.py
```

The API tests use deterministic synthetic prices. The browser test runs the hosted app on loopback, verifies browser isolation, changes simulation and stress settings, reads the exported PDF and checks mobile width. CI runs these checks on pushes and pull requests.

## Hosting

Use the hosted entry point from this directory for a local rehearsal.

```sh
.venv/bin/python -m uvicorn server:app --app-dir backend --port 8000
```

Open http://127.0.0.1:8000/ and confirm that /health reports browser storage. The Dockerfile uses this entry point and reads PORT. For Docker, run `docker build -t portfolio-lab .` and `docker run --rm -p 127.0.0.1:8000:8000 portfolio-lab`.

For Render, place this folder's contents at the repository root. Connect the repository as a Blueprint using render.yaml. Review the plan, costs and access settings before creating resources. Smoke-test the example and verify data access separately. Keep the desktop launcher private.

### Before public release

Historical and search requests depend on Yahoo Finance via yfinance. Requests may be blocked, delayed or rate limited. Confirm data redistribution rights and provider terms before public hosting. Configure request limits, monitoring and access controls appropriate to your host. There is no account system or trading integration. The font license is in web/assets/OFL.txt.
