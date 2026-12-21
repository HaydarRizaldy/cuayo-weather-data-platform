# Publishing the dashboard (Vercel)

The dashboard is a static site (`dashboard/build`) rebuilt every day by `dashboard.yml`,
the last job of `daily.yml`. The **deploy job only runs when the repo variable
`PUBLISH_DASHBOARD` is `true`**. Until then, builds stay private (a workflow artifact).

How it deploys: the built folder is packaged as a Vercel
[Build Output API v3](https://vercel.com/docs/build-output-api/v3) directory
(`scripts/prepare_vercel_output.sh` + `deploy/vercel/config.json`) and uploaded with
`vercel deploy --prebuilt --prod`. Vercel runs no build and needs no database access; the data
is already inside the static files. After deploying, the job requests every page on the
production domain and fails if any returns something other than 200.

## Before going public

- [ ] The analysis branch is merged and production's marts are rebuilt (PRD §12f).
- [ ] You're comfortable publishing under BMKG's terms (PRD §3a, `docs/compliance/BMKG.md`):
      every page carries the BMKG attribution and the original-vs-derived label.
- [ ] The repo can stay private; Vercel doesn't need access to it.

## One-time setup (about 10 minutes)

**Done 2026-12-21:** project `cuayo`, live at https://cuayo.vercel.app; the token, org/project IDs and `DASHBOARD_URL` are in GitHub. Repeat these steps only to rotate the token or recreate the project.

Everything below uses a token, so `vercel login` and `vercel link` aren't needed.

1. **Create a token:** vercel.com → Account Settings → Tokens → Create.
   - Name: `cuayo-github-actions`
   - Scope: your personal account (Hobby), not a team
   - Expiration: 1 year (add a reminder to rotate it)

   Copy it; Vercel shows it once. Never commit it.

2. **Create the project** in your own terminal (the token is read without echoing):

   ```bash
   read -rs VERCEL_TOKEN && export VERCEL_TOKEN
   curl -s -X POST https://api.vercel.com/v11/projects \
     -H "Authorization: Bearer $VERCEL_TOKEN" -H "Content-Type: application/json" \
     -d '{"name":"cuayo"}' | python3 -c 'import sys,json; p=json.load(sys.stdin); print("project:", p.get("id"), "owner:", p.get("accountId"), p.get("error",""))'
   ```

   `cuayo.vercel.app` and `cuayo-weather.vercel.app` were free on 2026-12-18. If `cuayo` is
   taken, use another name; the domain is then `<name>.vercel.app` (check the project's
   Domains page).

3. **Store the settings in GitHub** (secrets are prompted, never echoed):

   ```bash
   cd cuayo-weather-data-platform
   printf %s "$VERCEL_TOKEN" | gh secret set VERCEL_TOKEN
   gh variable set VERCEL_ORG_ID     --body <owner id from step 2>
   gh variable set VERCEL_PROJECT_ID --body <project id from step 2>
   gh variable set DASHBOARD_URL     --body https://cuayo.vercel.app
   unset VERCEL_TOKEN
   ```

## Go live

```bash
gh variable set PUBLISH_DASHBOARD --body true
gh workflow run dashboard.yml          # or wait for the next daily run (08:37 WIB)
gh run watch                           # build → deploy → smoke test
```

From then on, every daily run publishes the fresh build.

## Pause or take down

- **Stop publishing updates:** `gh variable set PUBLISH_DASHBOARD --body false`. The last
  deployment stays online.
- **Take it offline:** Vercel → project `cuayo` → Settings → delete the project, or remove
  the production deployment.

## Notes

- **Cost:** Vercel Hobby (free, personal, non-commercial). The deploy job adds about 1 GitHub
  Actions minute per day.
- **Deployment-specific URLs** (`cuayo-<hash>.vercel.app`) sit behind Vercel Authentication
  on Hobby. Only the production domain is public, which is why the smoke test uses
  `DASHBOARD_URL`.
- **Custom domain** (for example a subdomain of the portfolio): add it in the Vercel project,
  then update `DASHBOARD_URL`.
- **Security headers and routes** are in `deploy/vercel/config.json`: `/accuracy` serves
  `accuracy/index.html`; `_app/immutable` assets are cached for a year.
