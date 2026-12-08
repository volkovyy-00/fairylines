<!-- Tier: CORE -->

# contracts/conventions.md : rules every component follows. Contracts win over SPEC where they differ.

## Times
1. Every timestamp in JSON is an ISO 8601 string with an explicit offset, except exactly these integer epoch-second fields: `snapshot_ts`, `vehicle_ts` (lake and detector input), `fix_ts` (live file rows), `alert_start` (official alert start). Epoch seconds are UTC.
2. Display and jam times are Prague local with `+01:00` (December): `2026-12-09T13:41:20+01:00`. This covers `ts` of the live file, jam and anomaly times, `official.first_seen`, event envelope `ts`, `Gap.from`/`Gap.to` in `/api/anomalies/{day}` and `/api/history/index` (the batch pass converts them from the manifest), and `asof` of a per-jam `Forecast` (`incident.json`).
3. Storage times are UTC with `Z`: the `jam_id` time, and per-record `created_at` / `responses[].at` of the Better Stack state file, e.g. `2026-12-09T12:45:00Z`.
4. Strings copied from `lake/manifest.json` (`generated_at`, `first_ts`, `last_ts` in `/api/stats`, and the whole body of `/manifest.json`) are passed through unchanged, e.g. `2026-11-29T23:00:04+00:00`. They are never rewritten, never compared as strings: parse with `Date.parse` / `datetime.fromisoformat`.
5. Compact marks: `t` in API paths and page URLs is Prague local `YYYYMMDDTHHMM` (a 5-minute mark, e.g. `20261209T1345`). The page URL also accepts `YYYYMMDDTHHMMSS` (e.g. `20261209T134120`), snapped down to the 10 s step.  `h=HH` in a lake partition is a UTC hour (Prague hour minus 1 in December).
6. The service date is the Prague calendar date; the engine rolls over at 00:00 Prague (contracts/openapi.yaml, closure route). Trips after 24:00 of the previous date are ignored.

## Coordinates
Every coordinate in JSON or code is latitude first: `geom` of an Edge is `[lat, lon]` pairs (`derived.json`), chunk rows are `[lat_e5, lon_e5]`, rows of the live file are `lat` then `lon`. `contracts/design/map-api.ts` uses `{lat, lon}` objects. The swap to MapLibre's `[lon, lat]` happens in one function, `toLngLat(lat, lon)` in `web/src/map/coords.ts`, owned by 7.8, and nowhere else. The one exception is `.geojson` files (`contracts/markets.geojson`): they stay `[lon, lat]` as GeoJSON requires, are read as GeoJSON and do not go through `toLngLat`.

## Ids and labels
- stop_id `U1019Z1P`; edge id `{stop_id}>{stop_id}`, `U163Z2P>U237Z1P`; `area_key` `area:{smallest stop_id of the area}`, `area:U1019Z1P` (the prefix is part of the value); `jam_id` `{edge id}@{YYYYMMDDTHHMMSSZ}`. Stop ids hold no `:`.
- In URL paths `>` is `%3E` and `@` is `%40`; `:` is not encoded; on disk the file name is the raw `jam_id`.
- A line label is the `route_short_name`, i.e. the lake `route_id` without its leading `L`: `L22` becomes `"22"`. `lines[]`, `line`, filters and the legend always use the short form. Only lake rows and `v` rows of the live file carry the raw `route_id` (`"L22"`); the client strips the `L`.

## Names that differ on purpose
`edge` in LiveJam and AnomalyJam is the same string as `jam_key` in the per-jam file, e.g. `U163Z2P>U237Z1P`. `mode` in the live file is the badge (`LIVE` or `REPLAY`); `mode` in a jam is `live` or `replay` (lowercase).

## Page URL keys
The app's page URL carries only these keys: `t` (a replay moment, Times rule 5), `jam` (a jam_id, URL-encoded as in Ids and labels), `x` (speed `1`, `10` or `60`), `block` (a closure target: an edge key or an `area:` key, encoded the same way) and `min` (closure minutes, one of `10`, `20`, `30`, `60`). Examples: `/?t=20261209T1345&jam=U163Z2P%3EU237Z1P%4020261209T124500Z&x=10` and `/?block=area:U1019Z1P&min=30`. A `block` link always reopens the closure at `now`; `block` never sets `t`, so it never switches the app to REPLAY.
