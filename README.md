# CUAYO: Weather Data Platform

An end-to-end data platform and dashboard that checks **how accurate Indonesia's official BMKG weather forecasts are**, for anyone who relies on them (and for data engineers curious how it's built).

![Dashboard Preview](./assets/dashboard-preview.png)
*Overview in light and dark mode: BMKG's next-day temperature error and skill against a naive "same as yesterday" guess, highlights, and the next hours' forecast. Captured from the production-data build.*

🔗 **[Live Demo](https://cuayo.vercel.app)** | 📄 **[Documentation (PRD)](PRD.md)**

---

## ✨ Key Features
* **Bahasa Indonesia / English:** an ID / EN switch in the top bar translates every page; BMKG's weather categories appear in BMKG's own Indonesian wording.
* **Forecast accuracy, measured honestly:** every BMKG forecast for 20 places (12 across Jabodetabek, 8 major cities) is scored against Open-Meteo reanalysis by lead time (0–24 / 24–48 / 48–72 h), with temperature, humidity, wind, cloud and rain.
* **Skill, not just error:** the headline compares BMKG with a naive "same hour yesterday" forecast, so 0.8 °C means something.
* **Interactive visualizations:** place picker, forecast-vs-actual line chart, error-by-hour heatmap, error map, ranked tables with 95% ranges, rain contingency and per-category reliability.
* **Custom design:** sticky top-bar menu, CUAYO logo, Plus Jakarta Sans + Inter, glass cards, hourly tiles and a weather-map background tinted by the forecast, **light and dark mode** with a sun/moon switch, subtle motion that respects *reduce motion*, and a phone layout.
* **Earthquakes:** BMKG's public quake feeds merged into one clean event list, with publication delay, magnitude and depth.
* **Automated pipeline:** hourly collection, daily reanalysis + rebuild, with alerts when collection goes stale and a public timeline of any gaps.
* **Data integrity first:** idempotent loads, bad payloads quarantined, values BMKG omits shown as *not reported* (never 0), BMKG originals and CUAYO's derived figures labelled on every page, 104 dbt tests + 47 Python tests in CI.

## 🛠️ Tech Stack
* **Frontend:** [Evidence](https://evidence.dev) 40 (SvelteKit, Tailwind CSS): SQL + Markdown pages built to a static site, with custom Svelte components (top bar, stat cards, gauges, hourly tiles)
* **Data Visualization:** ECharts and Leaflet (via Evidence components), OpenStreetMap tiles
* **Backend & Pipeline:** Python 3.12 (httpx, psycopg), Dagster for orchestration, dbt for modelling and tests
* **Database:** PostgreSQL on Neon (production / test / dev branches)
* **Deployment:** GitHub Actions triggered by cron-job.org; Vercel (prebuilt static output, gated by `PUBLISH_DASHBOARD`)

## 🚀 Getting Started

### Prerequisites
* Python 3.12+ and [uv](https://docs.astral.sh/uv/)
* Node.js 22+ and npm
* A PostgreSQL database ([Neon](https://neon.tech) free tier works; the [Neon CLI](https://neon.tech/docs/reference/neon-cli) sets up `.env.local`)
* **No API keys:** BMKG and Open-Meteo are public APIs

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/HaydarRizaldy/cuayo-weather-data-platform.git
   cd cuayo-weather-data-platform
   ```

2. **Install dependencies**
   ```bash
   uv sync                          # Python
   cd dashboard && npm ci && cd ..  # dashboard
   ```

3. **Set up environment variables**
   Create a git-ignored `.env.local` in the root directory (`neon init --project-id <id> --org-id <id>` writes the first ones for you):
   ```env
   DATABASE_URL=postgresql://...            # pooled; collector, dbt, dashboard
   DATABASE_URL_UNPOOLED=postgresql://...   # migrations
   READER_DATABASE_URL=postgresql://...     # read-only role the dashboard uses (marts only)
   TEST_DATABASE_URL=postgresql://...       # throwaway branch: tests truncate tables here
   DEV_DATABASE_URL=postgresql://...        # optional: copy of production for model work
   ```

4. **Load data and build the models**
   ```bash
   uv run python -m ingestion.db             # apply migrations
   uv run python -m ingestion.bmkg_forecast  # collect BMKG forecasts once
   uv run python -m ingestion.earthquake     # collect BMKG earthquakes once
   uv run python -m ingestion.openmeteo      # reanalysis (first run backfills 365 days)
   uv run python -m transform build          # dbt: seeds, models, tests
   ```

5. **Run the dashboard**
   ```bash
   cd dashboard
   eval "$(cd .. && uv run python scripts/dashboard_env.py READER_DATABASE_URL --export)"
   npm run sources && npm run dev   # or: npm run build (static site in dashboard/build)
   ```
   Open `http://localhost:3000` in your browser to view the dashboard.

**Tests and tools:** `uv run pytest -q` (DB tests need `TEST_DATABASE_URL`) · `uv run ruff check .` · `./scripts/ci_dbt.sh` (CI's dbt checks; needs an empty database) · `uv run dagster dev -m orchestration.definitions` (asset graph UI).

## 📂 Project Structure
```text
├── ingestion/           # Collectors: BMKG forecasts + earthquakes, Open-Meteo; validate, load idempotently
├── migrations/          # SQL schema for raw/ops tables and the read-only reader role
├── dbt/                 # staging → intermediate → marts, 104 tests (incl. unit tests), seeds
├── transform/           # Runs dbt against a chosen database URL
├── orchestration/       # Dagster assets, jobs and schedules
├── dashboard/           # Evidence site: pages/, sources/ (SQL), components/ (TopBar, CuayoStat, …), static/
├── deploy/vercel/       # Vercel Build Output config (headers, routes)
├── scripts/             # CI checks, status report, dashboard/deploy helpers
├── tests/               # pytest: retries, quarantine, idempotency, time zones
├── docs/                # Operations (scheduling, deploy) and BMKG compliance record
├── .github/workflows/   # ci, ingest (hourly), daily (+ dashboard build/deploy)
└── PRD.md               # Full plan, data model, decisions and results
```

## 🗺️ Roadmap
- [x] Hourly BMKG collection, Open-Meteo reanalysis, earthquakes, dbt models with tests
- [x] Accuracy dashboard: skill vs baseline, forecast vs actual, time of day, map, rain reliability
- [x] Reliable scheduling (cron-job.org) with stale-collection alerts
- [x] Web deploy pipeline (Vercel, gated)
- [x] Publish the dashboard publicly ([cuayo.vercel.app](https://cuayo.vercel.app))
- [x] Daily automatic updates of the live site
- [x] Redesign: top-bar menu, light/dark mode, custom cards, readable charts and tables on phones
- [x] Overview: place search (⌘K), next hours, rain map timeline, accuracy over time, place ranking
- [x] ID / EN language switch on every page (remembered per browser; defaults to the browser's language)
- [ ] Re-read skill and rain reliability after 2–4 weeks of data; climatology baseline
- [ ] Case study write-up (M8)

## 📊 Data Sources & Attribution
- **Sumber: BMKG.** *Prakiraan Cuaca* and *Gempabumi* data, Badan Meteorologi, Klimatologi,
  dan Geofisika, https://www.bmkg.go.id/ (forecast API:
  https://www.bmkg.go.id/publik/cuaca/). Accessed from 2026-12-17 onward; each stored
  forecast records when it was fetched. Used non-commercially under BMKG's Open Data terms;
  values are kept exactly as published, and CUAYO's own analysis is labelled as derived.
  Compliance record: [docs/compliance/BMKG.md](docs/compliance/BMKG.md).
- Historical weather (reanalysis): weather data by **Open-Meteo.com**, CC BY 4.0.
- Map tiles: © OpenStreetMap contributors.
- Weather icons: [Meteocons](https://github.com/basmilius/weather-icons) by Bas Milius, MIT.

## 🤝 Contributing & License
This is a personal portfolio project by **Haydar Rizaldy** ([LinkedIn](https://www.linkedin.com/in/haydar-rizaldy/)); issues and suggestions are welcome. Please open an issue or submit a pull request.
The code is distributed under the **MIT License**. See [`LICENSE`](LICENSE) for more information.
The data is not covered by it and stays under its sources' terms: BMKG Open Data terms
(attribution "Sumber: BMKG", values unaltered) and Open-Meteo (CC BY 4.0).
