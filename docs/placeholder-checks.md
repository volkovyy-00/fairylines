<!-- Tier: CORE -->

# Placeholder checks (Render + edge)

These are checks run against the placeholder services on Render and the edge before 9 Dec. Every status below is UNVERIFIED until Yevhenii runs the check. Results are never invented: the person who runs a check replaces `UNVERIFIED` with the observed result and the date.

## 1. Client IP header

**What to check:** which request header carries the visitor's IP after the request passes the edge and the Render rewrite.

**Command or action:** deploy `placeholder/` (or a tiny echo route that returns the request headers) behind the edge. Request it, then read which header holds your own public IP.

```bash
curl -sS https://<host>/healthz -H 'X-Test: 1' -D -
```

Then call the debug echo route the same way and read the request headers it returns.

**Expected:** `CF-Connecting-IP`.

**Status:** `PASS`, 7 Dec 2026 14:47 CET. `GET https://fairylines.app/api/echo/ip-1` through the `/api/*` rewrite to the temporary echo server (PR #20) on `fairylines-api`: the requester's own public IP arrived in `CF-Connecting-IP` (also in `True-Client-IP` and first in `X-Forwarded-For`).

**Who runs it:** Yevhenii

The per-IP rate limit in `contracts/openapi.yaml` keys on this header; if no header carries the real client IP, per-IP limits are off (`contracts/components.md` 7.6, Outputs).

## 2. `%3E` and `%40` in paths through the Render `/api/*` rewrite

**What to check:** an incident id with `%3E` (`>`) and `%40` (`@`) passes the static site's `/api/*` rewrite and reaches the API, decoded once.

**Command or action:**

```bash
curl -sS -o /dev/null -D - -H 'Range: bytes=0-0' 'https://<web-host>/api/incident/U1Z1P%3EU2Z1P%4020261209T124500Z'
```

A GET with a one-byte `Range`, not a HEAD: the check keeps a Range GET (the app also answers HEAD on every GET route, `contracts/openapi.yaml`).

**Expected:** the request reaches the API with the id decoded once: 404 `not_found` from the API, not 400 or 502.

**Status:** `PASS`, 7 Dec 2026 14:47 CET, exact command, temporary echo server (PR #20) on `fairylines-api`: `HTTP/2 404`, `content-type: application/json`, `cache-control: no-store`, `x-render-origin-server: fairylines-echo`; `x-echo-raw-path: /api/incident/U1Z1P%3EU2Z1P%4020261209T124500Z` (the rewrite passed it unchanged), `x-echo-decoded-path: /api/incident/U1Z1P>U2Z1P@20261209T124500Z` (decoded once). No 400 or 502.

**Who runs it:** Yevhenii

## 2b. `Content-Encoding: gzip` through the rewrite

**What to check:** a `.json.gz` file passes the static site's rewrite with `Content-Encoding: gzip` and `Content-Type: application/json` intact (`contracts/cache-headers.md`).

**Command or action:**

```bash
curl -sS -o /dev/null -D - -H 'Accept-Encoding: gzip' 'https://<web-host>/live/latest.json.gz'
```

**Expected:** `content-encoding: gzip` and `content-type: application/json`, status 200.

**If check 2 or 2b fails:** report it to the coordinator before M0 (11:00) with the status and headers seen. The owner decides the fallback (for example one web service that serves `web/dist` and the API from one origin, so no rewrite exists). Nothing is built for it before the check.

**Status:** `PASS`, 7 Dec 2026 14:47 CET, exact command, temporary echo server (PR #20) on `fairylines-api` via a `/live/*` rewrite: `HTTP/2 200`, `content-encoding: gzip`, `content-type: application/json`, `cache-control: public, s-maxage=5, stale-while-revalidate=10`; body gunzips to `{"echo":true}`.

**Who runs it:** Yevhenii

## 3. `/go` redirect

**What to check:** once the short domain is attached, `/go` answers a 301 to `/` and keeps the query string. Until then there is no `/go` rule and nothing to check (`contracts/cache-headers.md`, `/go` row).

**Command or action:**

```bash
curl -sSI 'https://<web-host>/go?x=1'
```

**Expected:** 301 with `Location` pointing to `/`, query string kept (`/?x=1`).

**Status:** `PASS`, 7 Dec 2026 14:03 CET. `curl -sSI 'https://fairylines.app/go?t=1&jam=x'`: `HTTP/2 301`, `location: /?jam=x&t=1` (query kept, parameter order swapped).

**Who runs it:** Yevhenii

The result settles the UNVERIFIED mark on the `/go` rule in `contracts/components.md` 7.11.

## 4. HTTP Range on `prague.pmtiles`

**What to check:** the static site answers byte-range requests for `prague.pmtiles`.

**Command or action:** `<url>` is the full URL of `prague.pmtiles` on the static site.

```bash
curl -sSI -H 'Range: bytes=0-16383' <url>
```

**Expected:** 206 with a `Content-Range` header.

**Status:** `PASS`, 7 Dec 2026 14:03 CET. `curl -r 0-99 https://fairylines.app/prague.pmtiles` (a Range GET, `docs/PRE-DAY.md` form): `206`, `content-range: bytes 0-99/26046995`.

**Who runs it:** Yevhenii

## 5. Edge cache "All files" HIT

**What to check:** with edge caching set to "All files", a repeat request to a cacheable API URL is served from the edge cache.

**Command or action:** pick a GET whose Cache-Control in `contracts/cache-headers.md` allows caching. Request it twice in a row and read the cache header of the second response.

```bash
curl -sSI 'https://<web-host>/api/<cacheable-path>'
curl -sSI 'https://<web-host>/api/<cacheable-path>'
```

**Expected:** the second response shows `cf-cache-status: HIT` (or the host's equivalent).

**Status:** `FAIL`, 7 Dec 2026 14:49-14:50 CET, `fairylines-api` edge caching "All files", path `/api/stats` (`public, s-maxage=10`) on the temporary echo server (PR #20): through `https://fairylines.app/api/stats` (the `/api/*` rewrite) every response is `cf-cache-status: BYPASS` and reaches the origin (HEAD and GET forms, `x-echo-hit` rises each time). Directly on `https://fairylines-api.onrender.com/api/stats` the same path gives `MISS` then `HIT` with the same `x-echo-served-at`. Fallback: none written.

**Who runs it:** Yevhenii

## 6. `.node-version` 24.22.3 used by the Render static build

**What to check:** the Render static site build uses Node 24.22.3 from `.node-version`, not Render's default.

**Command or action:** open the latest build log of the static site (`fairylines-web`) in the Render Dashboard. Read the line where Render prints the Node.js version it uses and the file it took it from.

**Expected:** Node 24.22.3, read from `.node-version`.

**Status:** `PASS`, read 7 Dec 2026 between 14:51 and 14:54 CET from the owner's screenshot of the latest `fairylines-web` build log (deploy 4 Dec 2026 17:44 CET, commit `8f72978`): `==> Using Node.js version 24.22.3 via /opt/render/project/src/.node-version`.

**Who runs it:** Yevhenii

## 7. `Authorization` header and the edge cache

**What to check:** an `Authorization` header (sent only on `/admin/*`, `contracts/openapi.yaml`, visitor route rules) never changes what the edge cache stores or serves.

**Command or action:** request one cacheable visitor URL twice, the second time with a bogus `Authorization` header, then request one `/admin/*` route twice with the real bearer.

```bash
curl -sS -o /dev/null -D - 'https://<web-host>/api/<cacheable-path>'
curl -sS -o /dev/null -D - -H 'Authorization: Bearer x' 'https://<web-host>/api/<cacheable-path>'
curl -sS -o /dev/null -D - -H 'Authorization: Bearer <ADMIN_TOKEN>' 'https://<api-host>/admin/demo-candidates'
curl -sS -o /dev/null -D - -H 'Authorization: Bearer <ADMIN_TOKEN>' 'https://<api-host>/admin/demo-candidates'
```

**Expected:** the visitor URL answers the same cached body both times (`cf-cache-status: HIT` on the second); both `/admin/*` answers carry `Cache-Control: no-store` and never show `HIT`.

**Status:** `FAIL`, 7 Dec 2026 14:49-14:50 CET, `fairylines-api` edge caching "All files", temporary echo server (PR #20), `Bearer x` in place of the admin token (the echo checks no token). Visitor part: `https://fairylines.app/api/stats` without and with `Authorization` both `cf-cache-status: BYPASS`, no `HIT` (as in check 5). Admin part: both `https://fairylines-api.onrender.com/admin/demo-candidates` answers `cache-control: no-store`, `cf-cache-status: BYPASS`, never `HIT`. Directly on `https://fairylines-api.onrender.com/api/stats`, a request with `Authorization` got `HIT` with the same body as the one without. Fallback: none written.

**Who runs it:** Yevhenii

## Known so far (from the repo, SOURCED)

- Golemio URL and key header: `docs/PRE-DAY.md` lines 11 and 28 (section 5, "Sources" table and "Recorder", Polling). The feed URL is `https://api.golemio.cz/v2/vehiclepositions/gtfsrt/pid_feed.pb`; the key is sent as `X-Access-Token`.
- Golemio key budget: `docs/SPEC.md` line 106 (section 4, "Golemio key budget").
