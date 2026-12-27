# BMKG data: compliance record

Status: **in force** · last reviewed 2026-12-17

This file records how CUAYO uses BMKG data, the basis for it, and how each obligation
is implemented and tested. Update it whenever a source, endpoint, request pattern,
attribution text or public deliverable changes.

## 1. Basis

A reading of BMKG's official **Open Data documentation** and **Terms of Use**
(2026-12-17):

- Automated machine-to-machine access is permitted through the official Open Data
  endpoints.
- The forecast endpoint `https://www.bmkg.go.id/publik/cuaca/{kode_wilayah_tingkat_iv}`
  is documented on the official *Data Prakiraan Cuaca* page.
- Access is permitted as long as request limits are respected and BMKG's
  infrastructure isn't overloaded.
- **No separate written permission** is required for use within the documented Open
  Data scope.
- **Attribution (§9.1) and data integrity (§9.4) remain mandatory.**

This is an interpretation, not legal advice. BMKG's site returns HTTP 403 to automated
requests, so the section numbers and wording above come from reading the pages by hand.

**Re-check this basis if** CUAYO starts commercial use, redistributes BMKG data in bulk
(for example raw files or an API), uses endpoints outside the documented Open Data
pages, or if BMKG's terms change.

## 2. Endpoints used

| Data | Endpoint | Frequency | Requests per run (max, incl. retries) |
|---|---|---|---|
| Weather forecast (*Prakiraan Cuaca*) | `https://www.bmkg.go.id/publik/cuaca/{adm4}` (documented); older `api.bmkg.go.id/publik/prakiraan-cuaca?adm4=` redirects here | hourly at :17 UTC | one per active location × up to 3 attempts, capped by the limiter |
| Earthquakes (*Gempabumi*): latest, M5+, felt | `https://www.bmkg.go.id/publik/gempa`, `/gempa/m5`, `/gempa/dirasakan` | hourly | 3 feeds × up to 3 attempts = 9 |

## 3. Obligations and how they're met

| # | Obligation | Implementation | Verified by |
|---|---|---|---|
| 1 | **At most 60 requests/minute/IP, conservatively throttled** | `ingestion.http.RateLimiter`: at most **45 request attempts per rolling minute** for forecasts, **retries included** (every attempt takes a slot). Earthquakes: at most 9 per run. Combined worst case 54 < 60, leaving margin because GitHub runners share IPs. A 429 response is honoured with `Retry-After` | `test_rate_limiter_caps_starts_per_window`, `test_retries_count_against_the_rate_limit`, `test_default_budget_stays_under_bmkg_limit`, `test_f2_honours_retry_after` |
| 2 | **"Sumber: BMKG"** | `dashboard/components/Attribution.svelte`, on every dashboard page; the README *Data sources* section. It follows the site's ID / EN switch: the Indonesian line is "Sumber: BMKG, *Prakiraan Cuaca*, Badan Meteorologi, Klimatologi, dan Geofisika, diakses …"; the English line is "Source: BMKG, *Weather Forecast*, Meteorology, Climatology, and Geophysical Agency, accessed …", so the literal wording shows in Indonesian only and English visitors see its translation | Dashboard build in CI; page review |
| 3 | **Source title, access date, direct source URL** | Same component: *Prakiraan Cuaca* + `https://www.bmkg.go.id/publik/cuaca/`, or *Gempabumi* + `https://www.bmkg.go.id/publik/gempa`. The access date is the latest fetch date (WIB), formatted in Postgres | Page review |
| 4 | **Original vs derived results kept clearly distinct** | `dashboard/components/DataLabel.svelte`. *BMKG original data* (blue): Latest forecast, Earthquakes. *CUAYO analysis, derived from BMKG data* (amber): Overview, Accuracy, Data quality. Derived columns on original pages are labelled (for example "Lead (h, CUAYO)", "Possible duplicate (CUAYO check)"). The attribution adds "not an official BMKG product" on derived pages | Page review |
| 5 | **Data integrity (§9.4): values as published** | Values are stored as exact decimals (`numeric`, migration 005; before that, `real` turned 0.1 into 0.100000001490116). They are never rounded, corrected or gap-filled. Missing values stay NULL, never 0 (BMKG often omits rainfall). Raw responses are kept 90 days. Times are stored in UTC and converted for display only, and BMKG's own local time is checked against every row | dbt tests (accepted ranges, NULL-rate monitoring, `assert_bmkg_local_time_matches_timezone`); unit test `rain_window_is_unknown_when_an_hour_is_missing`; the dashboard rainfall text was checked equal to the stored value (315/315) |
| 6 | **Comparisons are honest** | "Actual" weather is Open-Meteo **reanalysis** (a model estimate), labelled as such on every page that uses it. Small samples carry an *Early results* warning | Page review |

## 4. Public deliverables

With the basis above, public deliverables are **not blocked by a permission request**.
Each one still needs the owner's go-ahead and the attribution and labels above:

| Deliverable | State |
|---|---|
| GitHub repository | Private. Making it public is the owner's call; it contains small BMKG response samples as test fixtures, attributed in the README |
| Evidence dashboard | Built daily as a private GitHub artifact; deploying it publicly (e.g. Vercel) is the owner's call |
| Portfolio case study | Must use the attribution format and keep original and derived figures distinct |

## 5. Change log

| Date | Change |
|---|---|
| 2026-12-17 | Initial assessment treated republication as needing BMKG's written permission; repo kept private, dashboard gated |
| 2026-12-17 | Active locations 27 → 20: 20 forecast requests per run (was 27); budget unchanged |
| 2026-12-21 | Attribution line follows the ID / EN switch; the English version keeps "(Sumber: BMKG)" and the Indonesian source title |
| 2026-12-27 | The credit shows one language at a time. The English line is a translation ("Source: BMKG", English title); the literal "Sumber: BMKG" stays in the Indonesian version and the README |
| 2026-12-17 | A review of the Open Data docs and Terms of Use: no written permission needed within the documented scope; §9.1 attribution and §9.4 data integrity mandatory. Throttle tightened to 45/min, retries included; original/derived labels added; values stored exactly |
