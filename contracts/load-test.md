<!-- Tier: CORE for the smoke test (row 19). The full gate, Tests A and B, is STRETCH (S13). -->

# Load test: the smoke test and the k6 gate

Tier: **CORE** (row 19): the smoke test. **STRETCH (S13)**: the full gate, Tests A and B.
Source: `contracts/components.md` section 7.11 and the owner's review round of 3 Dec 2026 (D8). Tier rows are in `docs/SPEC.md` section 7; STRETCH detail is in `docs/STRETCH.md`. This file is prose and tables. Agents write the k6 script from it on the day.
Tool: Grafana k6 v2.4.0. Run from one laptop, so all traffic shares one IP, as phones behind one venue NAT do.

# Part 1. Smoke test (CORE, row 19)

One k6 run. Nothing else is needed for CORE.

| Setting | Value | Basis |
|---|---|---|
| Runs | 1 | design choice |
| Virtual users | 50 | design choice |
| Duration | 60 s | design choice |
| URLs | the warm list, `contracts/warm-urls.txt`; each user walks the list in order and starts again | design choice |
| Target | the public URLs, after the final deploy | design choice |
| Start condition | only when `/healthz` says `build: idle` and `/api/history/index` answers 200 | design choice (HC-31) |
| Redirects | k6 follows redirects (the `now` closure URLs answer 302) | design choice (HC-31) |
| Header | every request carries `Authorization: Bearer {ADMIN_TOKEN}`, so the per-IP limits of `contracts/openapi.yaml` do not apply (one laptop is one IP) | design choice (HC-31) |

Pass, both must hold:

| Measure | Pass | Basis |
|---|---|---|
| Unexpected statuses | zero | design choice |
| `/healthz` | under 100 ms, on the API's onrender host | UNMEASURED target |

- Expected statuses are every 2xx (after k6 has followed redirects), and, for closure URLs, 503 (it carries `Retry-After: 2`). Anything else is unexpected.
- `/healthz` is requested on the API's onrender host (the host named in the kickoff message), not on the public URL: the static site does not rewrite it. It is asked once before the run and once after it. Both answers must be under 100 ms.
- No request carries a query string or a cookie. The only custom header is the admin bearer above.
- The smoke test never calls an `/admin/*` route and can cause no Better Stack write. The admin bearer only lifts the per-IP limits.
- Contract choices of this file, not in the decisions: users walk the list in order, and a 503 from a closure counts as expected.

Warm rule (`warm.sh`, run after the final deploy and before the smoke test): it requests each URL of `contracts/warm-urls.txt` twice in a row and judges the second answer. Every URL must show `CF-Cache-Status: HIT`, except `/`, where `REVALIDATED` or `MISS` is accepted (`/` is `no-cache`, `contracts/cache-headers.md`). A `now` closure URL is judged by its redirect target.
- No ramp, no arrival rate, no latency percentile, no CPU or memory limit and no NAT run belong to the smoke test. Those are the full gate.

# Part 2. Full gate (STRETCH, S13)

Built only if the 14:45 checkpoint is green. Everything below this line belongs to the full gate. Agents write `load/qr.js` from it.

## What it models

About 50 people scan the QR at once and open the app on their phones. A pitch audience over Meet is smaller than this; the margin is deliberate. The gate uses a margin above that.

| Setting | Value |
|---|---|
| Executor | ramping arrival rate |
| Arrivals | 150 in 20 s |
| Target | the public URLs, after the final deploy |
| Live polling per user | the live file every 10 s for 120 s |
| Closure requests per user | 3 |

## What each arrival does

| Step | Requests |
|---|---|
| 1. Load the page | the page (`/`), its JS, 6 PMTiles ranges |
| 2. Load the data | `/manifest.json`, `/live/latest.json.gz`, `/api/incidents/live`, the featured `/api/incident/{featured_jam_id}`, one `/api/anomalies/{day}`, 2 chunks |
| 3. Stay | poll `/live/latest.json.gz` every 10 s for 120 s |
| 4. Block the track | 3 closure GETs, `/api/closure/{t}/{target}/{minutes}` |

Closure requests use the path-keyed URLs of `contracts/warm-urls.txt`. No request carries a query string, a cookie or a custom header.

## Tests

| Test | Tier | Closure keys | Purpose |
|---|---|---|---|
| A | STRETCH (S13) | every user asks for the same one preset | 50 identical requests cost one computation; everything else is a cache hit |
| B | STRETCH (S13) | 50 unique valid closure keys | cold computations under load; the 503 path |

## Expected statuses

The script declares which statuses count as expected: every 2xx, and 503. Anything else is an unexpected status and fails the gate.
A 503 from a closure carries `Retry-After: 2`. The script waits that long, retries once, and the retry must return 200.

## Thresholds (the gate)

| Measure | Pass |
|---|---|
| Unexpected statuses | zero |
| 503s | under 10 % of closure requests |
| Retry after a 503 | every 503 retried once after `Retry-After`, and returns 200 |
| `checks` rate | 1 |
| Cached requests, p95 | under 800 ms |
| Cold closure, p95 | under 3 s, measured on the 200 responses, retries included |
| Render CPU | under 70 % of 2 cores |
| Render memory | under 3 GB |

## Checked alongside the gate

| Check | Pass |
|---|---|
| Repeat requests | `CF-Cache-Status: HIT` on a repeat chunk and a repeat closure |
| `/healthz` | answers in under 100 ms while 2 cold closures run |
| Warm run | `warm.sh` passes the warm rule of Part 1 (HIT for every URL of `contracts/warm-urls.txt` except `/`; `now` closure URLs judged by the redirect target) |
| Warmed featured per-jam file | carries the Better Stack id, or `kind: failed` |
| Phones | the QR opens on one iPhone and one Android on mobile data (`contracts/pitch.md` section 11, Part B) |

## Notes

- One run moves about 0.75 GB of outbound data (an estimate; UNMEASURED at 2,700 vehicles in the live file).
- Run it after the final deploy and before the freeze. No deploys, Blueprint syncs, plan changes or restarts from before the presentations until the QR window closes.
- The gate never calls an `/admin/*` route and can cause no Better Stack write.
- All thresholds are targets. None has been measured before the day (UNMEASURED).
