# ScamShield CM collector

A one-page anonymous form where people share mobile money messages (scam or real) to build the ScamShield CM dataset. It's mobile-first and works in English and French. Submissions go to a Cloudflare D1 database and a private R2 bucket. `npm run export` pulls them into `../data/raw/` for labelling with [LABELLING.md](../LABELLING.md).

Everything runs as **one Cloudflare Worker** on the free tier:
- it serves the static page in `public/`
- it serves `POST /api/submit`

A single Worker (rather than Pages plus a Worker) keeps it on one origin with one deploy. It also lets the rate limiting binding work, since that binding isn't supported on Pages.

```
public/          the page: index.html, app.js, style.css, _headers (no build step)
src/index.ts     Worker: serves the page, handles submissions
src/validate.ts  field and image validation (unit tested)
src/turnstile.ts Turnstile server-side check
migrations/      D1 schema
scripts/export.ts  npm run export
test/            vitest tests
```

## Privacy and safety

**What is stored**
- Each submission's message text, the cleaned screenshot, the three answers and the date (`YYYY-MM-DD`, Cameroon time).
- No IP address, user agent, exact time, cookies or analytics.

**Screenshots**
- The browser redraws the screenshot on a canvas and re-exports it as a JPEG of at most 1600px, before upload. This applies however it was added: file picker, paste (Ctrl+V) or drag and drop. This strips EXIF data such as GPS location and phone model. The original file is never sent.
- The server accepts only JPEG, PNG or WebP, checked by the file's first bytes (magic bytes), up to 5 MB.
- Screenshots go to a **private** R2 bucket, with no public URL. Only the Worker (to write) and your own wrangler login (to export) can reach them.

**Abuse protection**
- Every submission needs a valid Cloudflare Turnstile token, verified on the server. Turnstile is the only third-party script on the page. Note that as a Cloudflare service it does see the visitor's IP, like any website they load.
- Rate limit: 5 submissions per minute per client. The limiter key is an HMAC of the IP and today's date with a secret salt, computed in memory and never stored. It can't be reversed and changes daily.

**Relevance check (warning only)**

The page warns, but never blocks, when something doesn't look like a mobile money message. The person can always press "Send anyway".
- **Message text:** checked in the browser against a list of money words in English, French and Pidgin (`public/relevance.js`).
- **Screenshots:** sent to `POST /api/check-image` as soon as they are added. Workers AI (`@cf/google/gemma-4-26b-a4b-it`) answers whether the image shows a message or a mobile money screen.
  - The image is only held in memory for that call, never stored or logged.
  - These checks have their own rate limit (10 per minute per client).
  - If the AI fails or the free daily allowance (10,000 neurons) runs out, no warning is shown.
- **Flagged submissions:** if someone sends anyway after a warning, the row gets `flagged = 1`, so likely junk is easy to filter at export time.

**Logging**
- Workers Logs (`observability`) is turned off in `wrangler.jsonc`, because invocation logs would record request headers including the client IP.
- The code never logs requests.

## Local development

Requires Node 20+.

```bash
cd collector
npm install
cp .dev.vars.example .dev.vars        # Cloudflare's Turnstile test keys, not real secrets
npm run db:migrate:local              # create the table in the local D1 database
npm run dev                           # http://localhost:8787
```

`wrangler dev` simulates D1, R2 and the rate limiter locally, in `.wrangler/` (gitignored). Workers AI has no local version: the screenshot check calls the real service, so it needs `npx wrangler login` and uses the same free daily allowance.

The test keys always pass. To see a failed security check, set `TURNSTILE_SECRET_KEY=2x0000000000000000000000000000000AA` in `.dev.vars` and restart.

Checks:
```bash
npm test             # validation + "no em/en dashes in the page" tests
npm run typecheck
```

## One-time Cloudflare setup

All commands run from `collector/`.

1. **Log in**
   ```bash
   npx wrangler login
   ```
2. **Create the D1 database**, then copy the printed `database_id` into `wrangler.jsonc` (it is not a secret):
   ```bash
   npx wrangler d1 create scamshield-collector
   npm run db:migrate:remote
   ```
3. **Create the R2 bucket.** It is private by default. Do **not** enable the r2.dev public URL or attach a custom domain.
   ```bash
   npx wrangler r2 bucket create scamshield-screenshots
   ```
4. **Create the Turnstile widget** in the Cloudflare dashboard (Turnstile > Add widget):
   - **Hostname:** your Worker's address, `scamshield-collector.<your-subdomain>.workers.dev` (plus your own domain if you add one later).
   - **Widget mode:** Managed.
   - **Site key:** public. Put it in `wrangler.jsonc` under `vars.TURNSTILE_SITE_KEY`, replacing the test key.
   - **Secret key:** keep it for the next step.

## Secrets

The Worker needs two secrets:

| Name | Value |
| --- | --- |
| `TURNSTILE_SECRET_KEY` | the Turnstile widget's secret key |
| `RATE_LIMIT_SALT` | a long random string: `openssl rand -hex 32` |

For the **first deploy**, send the code and secrets together:

1. Create `.env.production` (gitignored) containing:
   ```
   TURNSTILE_SECRET_KEY=...
   RATE_LIMIT_SALT=...
   ```
2. Deploy with it:
   ```bash
   npx wrangler deploy --secrets-file .env.production
   ```
3. Delete the file afterwards. Secrets stay on the Worker across later deploys.

To **change one later**: `npx wrangler secret put TURNSTILE_SECRET_KEY` (this redeploys the Worker immediately).

If a secret is missing, the API refuses all submissions rather than skipping the check.

## Deploy

```bash
npm test && npm run deploy
```

The site is then live at `https://scamshield-collector.<your-subdomain>.workers.dev`. Add `?lang=fr` to a link to open it in French. Otherwise the page follows the phone's language.

## Export submissions

```bash
npm run export
```

This uses your own `wrangler login`, so there are no API tokens to manage.

**What it does**
1. Downloads every submission with `exported = 0`:
   - `../data/raw/submissions_YYYY-MM-DD.csv`, UTF-8. The file is never overwritten: a second export on the same day writes `_2`, and so on.
   - `../data/raw/images/<submission id>.jpg` for each screenshot.
2. Only then marks those rows `exported = 1`. If something fails, the remaining rows are retried next time.

`data/` is gitignored, so none of this is committed.

**Options**
- `npm run export -- --local` exports from your local `wrangler dev` data instead.
- `--out DIR` writes somewhere else.

CSV columns: `id, created_date, text, image_file, submitter_says_scam, channel, lost_money, sender, flagged`. `sender` is `name` (an operator name such as MobileMoney or OrangeMoney), `phone_number`, `unknown`, or empty when not answered; the number itself is never collected. `flagged` is 1 when the person was warned that it didn't look like a mobile money message and sent it anyway.

The text is exactly what the public typed. Load it with pandas, or import it as text in a spreadsheet, rather than double-clicking it open: a message starting with `=` or `+` could be treated as a formula.

## Free tier limits (for reference)

The free plan covers far more than this form needs:
- Workers: 100k requests/day
- Workers AI: 10,000 neurons/day (each screenshot check uses a small part of this; see Workers AI > usage in the dashboard)
- D1: 5 GB
- R2: 10 GB storage
