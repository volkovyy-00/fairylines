<!-- Tier: CORE. The STRETCH rows are marked in the Tier column. -->

# Cache headers

Tier: **CORE**, with STRETCH rows marked.
This file is the single source for cache headers. The endpoint table of old spec section 4 is gone from `docs/SPEC.md`; its strings were copied here character for character. `contracts/openapi.yaml` and section 7.6 of `contracts/components.md` repeat them; if they differ, this file wins.

Rules:
- Every response sets `Cache-Control` itself. No cookies anywhere.
- The edge cache stores only GET and HEAD responses.
- The app must still be correct with edge caching off.
- `.json.gz` files are sent with `Content-Encoding: gzip` and `Content-Type: application/json`.

| Route or path | Served by | Tier | Case | Cache-Control |
|---|---|---|---|---|
| `/` and `/index.html` | static site | CORE | always | `no-cache` |
| /go | static site redirect (301) | CORE | always | none (a 301 is permanent, so add it only with the final domain). The kickoff message states "domain attached: yes/no". If yes, `render.yaml` carries the `/go` rule from the first deploy; if no, scaffold leaves it as a commented block with the line `# add when fairylines.app is attached` and 7.11 acceptance does not test it. |
| `/assets/*` (hashed Vite files) | static site | CORE | always | `public, max-age=31536000, immutable` |
| fonts, sprites, `prague.pmtiles` | static site | CORE | always | `public, max-age=86400` |
| `GET /live/latest.json.gz` | API | CORE | always | `public, s-maxage=5, stale-while-revalidate=10` |
| `GET /api/incidents/live` | API | CORE | always | `public, s-maxage=10` |
| `GET /api/incident/{jam_id}` | API | CORE | open jam, and the featured jam | `public, s-maxage=10` |
| `GET /api/incident/{jam_id}` | API | CORE | any other closed jam | `public, s-maxage=3600` |
| `GET /api/anomalies/{day}` | API | CORE | past day | `public, s-maxage=3600` |
| `GET /api/anomalies/{day}` | API | CORE | today | `public, s-maxage=60` |
| `GET /api/closure/{t}/{target}/{minutes}` | API | CORE | current mark | `public, s-maxage=30` |
| `GET /api/closure/{t}/{target}/{minutes}` | API | CORE | older mark | `public, s-maxage=300` |
| `GET /api/closure/now/{target}/{minutes}` | API | CORE | the `now` redirect (302) | `public, s-maxage=10` |
| `GET /chunks/v1/{day}/{HHMM}.json.gz` | API | CORE | past days | `public, max-age=31536000, immutable` |
| `GET /chunks/v1/{day}/{HHMM}.json.gz` | API | CORE | today's closed chunks | `public, max-age=300` |
| `GET /chunks/v1/{day}/{HHMM}.json.gz` | API | CORE | the open chunk | `public, s-maxage=10` |
| `GET /chunks/v1/{day}/{HHMM}.json.gz` | API | CORE | a missing chunk (404) | `no-store` |
| `GET /api/history/index` | API | CORE | always | `public, s-maxage=60, stale-while-revalidate=60` |
| `GET /api/topology` | API | CORE | always | `public, s-maxage=3600` |
| `GET /api/presets` | API | CORE | always; `no-store` on 503 (`not_ready`, before today's graph is built) | `public, s-maxage=300` |
| `GET /api/stats` | API | CORE | always | `public, s-maxage=10` |
| `GET /manifest.json` | API | CORE | always | `public, s-maxage=10` |
| `GET /healthz` | API | CORE | always | `no-store` |
| `PUT /admin/upload/{path}` | API | CORE | always | `no-store` |
| `POST /admin/build` | API | CORE | always | `no-store` |
| `POST /admin/incident/{jam_id}` | API | CORE | always | `no-store` |
| `POST /admin/betterstack/pause` | API | CORE | always | `no-store` |
| `POST /admin/betterstack/resume` | API | CORE | always | `no-store` |
| `GET /admin/demo-candidates` | API | CORE | always | `no-store` |
| any 400, 404, 429 or 503 | API | CORE | always | `no-store` |
| `GET /chunks/v1/{day}/h{HH}.json.gz` | API | STRETCH (S1) | as the 5-min chunks | `public, max-age=31536000, immutable` for past days; `public, max-age=300` for today's closed files; `public, s-maxage=10` for the open one |
| `GET /api/evidence/{id}` | API | STRETCH (S8) | always | `public, s-maxage=3600` |
| `GET /events?since={seq}` | API | STRETCH (S9) | always | `no-store` |
| `/mcp` | API | STRETCH (S12) | always | `no-store` |

Notes:
- The per-jam file and the day's jam list are never `immutable`: a detector re-run may change them.
- Only a past day's chunk is `immutable`. The version is in the path (`v1`).
- "Current mark" for a closure = the current 5-minute mark. "Older mark" = an earlier mark of today.
- A 404 without `Cache-Control` would be kept by the edge for 3 minutes, so every error sends `no-store`.
- `index.html` uses `no-cache` so that a deploy shows at once.
- Tiers: every row is CORE except the hourly keyframes (S1), `/api/evidence/{id}` (S8), `/events` (S9) and `/mcp` (S12). `GET /api/history/index` is CORE since the 3 Dec review. The `?redo=` parameter of `POST /admin/build` is STRETCH (S0a); the route itself is CORE.
- The history index answers 404 `no-store` until the first batch pass has written it.
- In a URL path the `jam_id` is sent with `>` as `%3E` and `@` as `%40`.
