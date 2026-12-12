# Reliable 15-minute offline alarm (proposal)

GitHub Actions `schedule` runs of `watchdog.yml` fire only 1-3 times a day: 15 runs in each of the
weeks Nov 28 - Dec 4 and Dec 5 - 11, instead of ~670 at */15. Outages on Dec 4 (6:04 PM PHT, ~4 h),
Dec 7 (2:58 PM, ~6 h) and Dec 11 (8:57 PM) sent no alarm.

This folder runs the same check on **Cloudflare Workers** (free plan: cron triggers fire on
schedule, 100k requests/day). No server, no PC needed. The GitHub workflow stays as a backup.

## Setup (once, ~5 minutes)
1. Free account at https://dash.cloudflare.com, then on any computer with Node.js:
   ```
   npm i -g wrangler
   cd watchdog-worker
   wrangler login
   wrangler secret put TG_TOKEN      # same as the GitHub secret
   wrangler secret put TG_CHAT_ID    # 965419555
   wrangler secret put CHECK_KEY     # optional: any random string, enables the check URL
   wrangler deploy
   ```
2. Test: open `https://goldbots-watchdog.<your-subdomain>.workers.dev/?key=<CHECK_KEY>`; it shows
   `XM: last check-in N min ago (balance $.., equity $.., open trades ..)`.

Alternative without new code: a free cron-job.org job every 15 min that POSTs to the GitHub
`workflow_dispatch` API with a fine-grained token (Actions: write on this repo only). Dispatches
start within seconds, but each run takes ~30 s of Actions minutes.
