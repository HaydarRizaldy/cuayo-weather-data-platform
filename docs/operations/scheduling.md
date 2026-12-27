# Scheduling: cron-job.org triggers, GitHub runs

## Why not GitHub's scheduler alone

GitHub's `schedule:` trigger is best-effort: runs can be delayed or silently dropped, and a
dropped run leaves no failed run behind, so GitHub never emails about it. On this repo
(created 2026-12-17) the hourly `ingest` workflow fired on schedule **once** in its first
12 hours (14:28 UTC); every slot after it was dropped. The gap was only noticed by hand.

So an external scheduler, [cron-job.org](https://cron-job.org) (free), calls GitHub's
"run workflow" API (`workflow_dispatch`) on time. The jobs themselves still run on GitHub
Actions, unchanged.

| Workflow | Triggered by | When |
|---|---|---|
| `ingest.yml` (hourly BMKG collection) | cron-job.org only (GitHub schedule removed 2026-12-18) | every hour at :00 (runs start ~:01) |
| `daily.yml` (Open-Meteo, dbt build, status report, dashboard) | cron-job.org | 01:37 UTC = 08:37 WIB |
| `daily.yml` backup | GitHub `schedule` | 03:37 UTC; skips itself if a daily run already happened that UTC day |
| `dashboard.yml` | last job of `daily.yml` (`workflow_call`) | after every daily run; or by hand |

## Safety nets

- **Stopped collection fails the daily run.** `scripts/status_report.py` exits 1 if the
  newest BMKG forecast collection is more than 2 h old, so GitHub emails. Hours without a
  collection in the last 24 h are listed on the daily run page as a warning.
- **The backup schedule warns** ("No daily run from cron-job.org today") when it has to
  run the daily job itself.
- **cron-job.org emails** when a call fails (e.g. the token expired: GitHub returns 401),
  and disables a job after repeated failures.
- All jobs are idempotent: a duplicate or late run adds nothing twice.

## Setup (one-time, done by the repo owner)

### 1. GitHub token (fine-grained, this repo only)

GitHub → Settings → Developer settings → Personal access tokens → **Fine-grained tokens**
→ Generate new token:

- **Name:** `cuayo-cron-job-org`
- **Expiration:** the longest you are comfortable with (put a reminder to rotate it)
- **Repository access:** Only select repositories → `cuayo-weather-data-platform`
- **Permissions → Repository → Actions: Read and write** (Metadata: read is added
  automatically). Nothing else.

Copy the token; it goes only into cron-job.org (never into the repo).

### 2. cron-job.org jobs

Create an account, then set the account timezone to **UTC** (Settings), and create two
cron jobs (Advanced tab for method, headers and body):

| Field | Hourly job | Daily job |
|---|---|---|
| Title | `CUAYO ingest (hourly)` | `CUAYO daily` |
| URL | `https://api.github.com/repos/HaydarRizaldy/cuayo-weather-data-platform/actions/workflows/ingest.yml/dispatches` | `.../actions/workflows/daily.yml/dispatches` |
| Schedule | Every hour at minute **17** | Every day at **01:37** (UTC) |
| Request method | `POST` | `POST` |
| Request body | `{"ref":"main"}` | `{"ref":"main"}` |

Headers (both jobs):

```
Authorization: Bearer <the fine-grained token>
Accept: application/vnd.github+json
X-GitHub-Api-Version: 2022-11-28
Content-Type: application/json
User-Agent: cuayo-scheduler
```

A successful call returns **HTTP 204** (no body). Turn on cron-job.org's notification
"on failure" (and "when the job is disabled automatically").

Use the job's **Test run** button once: a new `ingest` run with event `workflow_dispatch`
should appear under Actions within a few seconds.

### 3. After the first on-time hourly runs

Remove the `schedule:` block from `ingest.yml` (it would otherwise double the hourly
Actions minutes whenever GitHub's scheduler does fire). Check:

```bash
gh run list --workflow ingest.yml -L 6 --json createdAt,event -q '.[]|.createdAt+" "+.event'
```

## Budget

Unchanged from PRD §12d: hourly ~745 min/month (1 billed minute per run), daily ~4 min/run
including the dashboard, plus CI. That fits the 2,000 free minutes of a private repo; public repos aren't metered. The backup guard job costs
1 billed minute a day (~30/month).

## Rotating or revoking

Generate a new fine-grained token with the same settings, paste it into both cron-job.org
jobs' `Authorization` header, then delete the old token on GitHub. If a token leaks,
delete it on GitHub first. With Actions read/write only, it can start and cancel this
repo's workflows and read their logs and artifacts,
but it cannot read the code or the Actions secrets.
