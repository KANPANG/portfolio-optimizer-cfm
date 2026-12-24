# Portfolio Lab · Industry map

Place industry-ui beside backend-v2. Stop any previous UI on port 5173. Run from the project root on macOS

    .venv/bin/python industry-ui/start.py

Open http://127.0.0.1:5173/ and choose Advanced tools → Choose stocks. The HTML file alone supports browsing the curated directory and previewing selections. Custom calculations and online search require the launcher and the existing v2 environment with yfinance. Preset examples reset custom inputs.

Select by sector or industry, change markets or type a name. Search online sends the query to Yahoo Finance via yfinance and returns matching equity listings on supported US and Canadian exchanges, independent of current filters. Results are limited and may be unavailable. Paste ticker symbols to add candidates manually.

The map uses curated groups for discovery. Tile size and colour do not encode prices or market value. The backend uses provider sectors, which may differ. Apply selection, then Screen stocks to check historical eligibility. The optimizer needs sector data, compatible CAD or USD history, and feasible constraints. A single sector cannot fill a portfolio under the default 40% cap. The limit of 30 applies to candidates per run.
