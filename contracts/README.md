<!-- Tier: CORE -->

# Contracts

Tier: **CORE**. This is the index of every contract file.
Contracts are data and descriptions only: schemas, OpenAPI, markdown and example JSON with placeholder values. No application code.
They are frozen before 9 Dec.

Contracts are the single source for shapes, routes, cache headers, thresholds, design tokens and the deck's rules.
`docs/SPEC.md` points here. It does not repeat these files. The two big tables of old spec section 4 (contract shapes; endpoints, tiers and cache headers) and its MCP paragraph now live only in the files below.
Where a contract and another file differ, the contract wins.

Tiers: **CORE** is built first. **STRETCH** is built only if the 14:45 checkpoint is green. No CORE part depends on a STRETCH part.
Every file states its tier on its first line or in a `tier` field. Mixed files mark their STRETCH parts.

| File | Tier | What it is | Read with |
|---|---|---|---|
| `README.md` | CORE | This index, the `samples/` rule and the map at the end. | `docs/PRE-DAY.md` |
| `openapi.yaml` | CORE (STRETCH routes marked `x-tier: STRETCH`) | Every route with tier, cache header, response schema and errors. Also: time-zone rules, path formats, rate limits, the compute pool, the closure response and its cache key, the live file, events, upload and admin routes. | `components.md` 7.6 |
| `schemas/lake.json` | CORE | The recorder's lake tables and `manifest.json`. `stop_updates` and `alerts`: names and types measured. Positions: names measured, types UNMEASURED. | `docs/PRE-DAY.md` |
| `schemas/derived.json` | CORE (STRETCH tables marked) | Files the app writes: segment graph (the `/api/topology` body), anomalies rows, demo candidates, the `lead` and jams-per-day counters of `/api/stats`, the Better Stack writer state, the evidence registry. | `components.md` 7.2 to 7.5 |
| `schemas/incident.json` | CORE | The per-jam file of `/api/incident/{jam_id}` (with `part_of`, `area` and `official`, which carries `match`, `first_seen` and `alert_start`), the body of `/api/incidents/live` (with `tram_flags[]`) and the body of `/api/anomalies/{day}`. | `components.md` 7.4 |
| `schemas/history.json` | CORE | The body of `/api/history/index`: 5-min bins over the whole recording, the jam list, the gaps and the doors. Hourly keyframes are not in it and stay STRETCH (S1). | `components.md` 7.12 |
| `detector.yaml` | CORE (keys marked `tier: STRETCH`) | Every detector threshold, the scheduled-hold list, the states, the bus flag, the lone-tram flag (`lone_flag`), the one-incident-per-stop-area rule (`part_of`), the feed-health rule and the test vectors. | `components.md` 7.4 |
| `betterstack.md` | CORE (STRETCH parts marked) | Better Stack calls, payload templates, metadata keys, guards, the breaker, fallback order, the free-plan test results. | `components.md` 7.5 |
| `chunks.md` | CORE (keyframes STRETCH, S1) | The 5-minute chunk format (positions only, no bearing), the 600 s rule, how a reader rebuilds a frame, the prefetch rule, and the tiers of the rewinder. | `components.md` 7.6, 7.12 |
| `cache-headers.md` | CORE (STRETCH rows marked) | One table: every route and static path with its Cache-Control. | `components.md` 7.6 |
| `capacity.yaml` | CORE (keys marked `tier: STRETCH`) | Per-mode vehicle capacity and the Snowdrift constants. | `docs/SPEC.md` 3, `components.md` 7.3 |
| `markets.geojson` | CORE (decoration) | One point per Christmas market: `id, name, lat, lon` and nothing else. Drawn as flat pins. Nothing is computed from it. | `design/` |
| `presets.json` | CORE | The closure presets for "Block the track here": two named edges and the rule that adds the 10 busiest edges. | `components.md` 7.3 |
| `pitch.md` | Deck contract (not an app component; Part B is acceptance for the app) | The deck contract: honesty rules, Meet render rules, 60 s pacing, the 7-beat list (keys, no event facts), `deck-data.json` shape, what the app owes the deck. The deck itself is outside this repo. | `docs/SPEC.md` 6b |
| `pitch.timeline.json` | Deck contract | The 60 s beat timing of the deck (B1 to B7) and the fallback files. | `pitch.md` |
| `placeholders.md` | CORE | The one placeholder list, the app's lead outcomes and honesty strings (sections 2, 6, 7). | `docs/SPEC.md` 6f |
| `severity.md` | CORE | The one severity definition (levels by queue and lines; the score ranks only), and the rule for the Better Stack floor. | `components.md` 7.5 |
| `load-test.md` | CORE smoke test (the full gate is STRETCH, S13) | The smoke test and the k6 gate: targets, URL list, thresholds. Spec only; agents write `load/qr.js` on the day. | `components.md` 7.11 |
| `warm-urls.txt` | CORE (STRETCH lines commented out) | The URL paths to warm after the final deploy. Spec only; agents write `warm.sh` on the day. | `components.md` 7.11 |
| `mcp_tools.json` | STRETCH (S12) | The four read-only MCP tools, each with name, description and input schema. | `components.md` 7.7 |
| `conventions.md` | CORE | Rules every component follows: times and offsets, coordinates, ids and labels, names that differ on purpose. | every component |
| `module-interfaces.md` | CORE | In-process Python signatures and owners, the forecast write rule, the state files under `derived/`. | every component |
| `components.md` | CORE (STRETCH parts marked) | One spec per component (sections 7.1 to 7.12; 7.10 removed 5 Dec, number kept), stack pins, component interfaces, full-lake builds, segment graph, phone performance budget. "Component 7.n" everywhere means section 7.n of this file. | `docs/SPEC.md` 7 |
| `design/map-api.ts` | CORE | The typed map interface: the only way web code talks to the map. Frozen at M0. | `components.md` 7.8, 7.9, 7.12 |
| `design/tokens.css` | CORE (two twinkle tokens and `--tram-tail` STRETCH, S10) | Design tokens as CSS variables. | `docs/design/DESIGN.md` |
| `design/tokens.ts` | CORE (`twinkle` and `tramTailPx` STRETCH, S10) | The same tokens for TypeScript. | `docs/design/DESIGN.md` |
| `design/maplibre-presets.json` | CORE (`tramTailPx` STRETCH, S10) | MapLibre paint presets. Its tier is stated in `design/bulb-sprite.md`, because the file has no `tier` field. The flag marker `tramFlag` is CORE and marks a lone tram only; a flagged bus is listed, not drawn. | `docs/design/DESIGN.md` |
| `design/bulb-sprite.md` | CORE (STRETCH parts marked) | The marks for stops, vehicles and pins, in words. | `docs/design/DESIGN.md`, `docs/SPEC.md` 6c |
| `design/phone-sketches.md` | CORE (STRETCH lines marked) | Layout sketches of the app's phone screen. | `docs/SPEC.md` 6a, 6e, 6f |

## `samples/` (not a contract file; copied by Yevhenii before 9 Dec)

- What: the hours of `{sample_event}`, from the hour before the stall to the hour after it clears, of every lake table. Plus that day's `PID_GTFS.zip` and one raw `.pb.gz`.
- Size: about 23 MB per recorded hour (MEASURED 30 Nov 2026, on the Pi).
- How: committed as plain Git (no LFS). Each file is under 100 MB.
- Use: turned into `fixtures/` on the day (`components.md`, section 7.1). The detector, Snowdrift and chunk acceptance checks run on it.
- `{sample_event}` is any one real recorded jam. The owner picks it before the day. It need not be the featured jam `{demo_event}`, which the batch pass chooses on the day.
- No stop name or time is typed in the repo. No file names the event by hand.

## Rules that hold in every contract file

- No hand-typed event facts: no stop name, date, time, tram count, line list or duration of a real event. Only placeholders, filled at run time from the batch pass. The two named closure presets in `presets.json` are timetable facts and stay. The pre-built deck is outside this repo and carries its own labelled illustrative values in `deck-data.json`.
- `{demo_event}` is the top owner jam of the whole recording in the order of `severity.md` (level, then score, then earliest `t_start`): the first row of `derived/demo_candidates.json`, so it is also the door of its day, until the owner's `POST /admin/incident/{jam_id}` names another. The runner-ups are the next rows. Candidates are owner jams only (`part_of` null, level at or above the floor), so `{demo_event}` always owns its incident.
- A jam is a stalled head tram with at least 1 tram queued behind it (E1 and E2). A lone tram is never a jam; after 600 s (10 min, design choice) it gets a flag (`lone_flag` in `detector.yaml`, `tram_flags[]` of `/api/incidents/live`).
- One Better Stack incident per stop area: a jam record carries `part_of`, the `jam_id` of the owner jam, or null (`part_of` in `detector.yaml`). A jam attaches when it shares a stop name with an owner that is not yet CLEARED, or that was CLEARED 600 s ago or less. The incident is resolved 600 s after its owner is CLEARED. If a stall fires again on the owner's `jam_key` inside those 600 s, the jam reopens and stays the owner of the same incident: no new create, and the window starts again at the next CLEARED.
- The start of the recording is `{first_ts}`: `first_ts` of the manifest = `min(snapshot_ts)` in the lake. `snapshot_ts` is epoch seconds (UTC). Screens show it in Prague time. No file types the time.
- Every number carries a tag: MEASURED (with source and date), SOURCED, MODELLED, UNMEASURED, "design choice" or "VERIFIED from source" (read from the recorder's source code, with the date).
- Time zones, in full: `openapi.yaml`, `info.description`.
- In a URL path, and in the `jam` parameter of a page URL, an edge key or a `jam_id` is sent with `>` as `%3E` and `@` as `%40`. On disk the file name is the raw `jam_id`.

## Placeholders left open

These are filled on the day from real responses or from the batch pass. They are never typed by hand.

Placeholder examples (`{ts}`, `{name}`) are not validated; fixtures and tests use real values, and format checking is on.

The one list of placeholder names for the whole repo is `placeholders.md`, section 2. `docs/SPEC.md` points to it. Contract files use those names for the same things:
`{demo_event}`, `{demo_stop}`, `{featured_jam_id}`, `{event_date}`, `{t_detect}`, `{detect_latency}`, `{asof}`, `{lead_outcome}`, `{lead_min}`, `{alert_seen}`, `{alert_start}`, `{incident_id}`, `{bs_status}`, `{bs_created_at}`, `{code}`, `{bs_title}`, `{bs_error}`, `{from_name}`, `{to_name}`, `{area_name}`, `{area_trams}`, `{area_lines}`, `{trams_now}`, `{n}`, `{n_queued}`, `{N}`, `{day}`, `{speed}`, `{first_ts}`, `{first_day}`, `{jams_total}`, `{lead_n}`, `{median_lead_min}`, `{jams_per_day_max}`, `{sample_event}`, `{custom-domain}`.
`featured_jam_id` in `/api/stats` is the first row of `derived/demo_candidates.json` until the owner's `POST /admin/incident/{jam_id}` names another jam, which then stays featured.
The written form of `{event_date}` is in `betterstack.md`, section 9.

Where the fields behind the newer names are specified:

| Placeholder | Field | Specified in |
|---|---|---|
| `{area_name}`, `{area_trams}`, `{area_lines}` | `area.name`, `area.trams_n`, `area.lines` of the per-jam file; set for every owner jam, so never null for the featured jam | `schemas/incident.json` (`Area`), `detector.yaml` (`area`) |
| `{lead_min}`, `{lead_outcome}` | `official.lead_min`, signed whole minutes, rounded toward zero; `official.lead_s` holds the seconds. `{lead_outcome}` is the string chosen from `official.outcome`, one of five (A, B, R, C, D). A lead is counted only on a stop match (`official.match` = `"stop"`); outcome R is a line match only, with null `lead_s` and `lead_min` and no minutes on screen. Both are shown in the app only, for every jam whose `official` is not null (every replay jam); the deck never shows or speaks anything about the open feed | `schemas/incident.json` (`Official`) |
| `{alert_seen}`, `{alert_start}` | `official.first_seen`, the open feed's own timestamp of the first version with the alert, shown HH:MM:SS Prague time; `official.alert_start`, the alert's own start time (epoch seconds), shown HH:MM Prague time. In the app only, under the `{lead_outcome}` line, when an alert was matched (outcome A, B or R): `FEED {alert_seen} · ALERT START {alert_start}`. When `alert_start` is null the line shows only the FEED part | `schemas/incident.json` (`Official`) |
| `{jams_total}` | `jams` (= `lead.n_jams`) in `/api/stats`: all jams (owners, attached, minor) | `openapi.yaml` (`Stats`), `schemas/derived.json` (`Lead`) |
| `{lead_n}`, `{median_lead_min}` | `lead.n_with_alert`, `lead.median_min` in `/api/stats`. They cover jams with outcome A or B only; outcome R is excluded from the count and from the median | `schemas/derived.json` (`Lead`) |
| `{jams_per_day_max}` | `jams_per_day_max` in `/api/stats`: owner jams (creates) on the busiest fully recorded day (defined in `betterstack.md`, section 8.1) with floor `major`. The floor is always `major`. Autopost is on if it is 12 or fewer, decided at M3, 13:45 | `openapi.yaml` (`Stats`), `schemas/derived.json` (`JamsPerDay`) |
| `{first_ts}`, `{first_day}` | `first_ts` of the manifest and of `/api/stats` | `schemas/lake.json` (`Manifest`) |
| `{demo_stop}` | a stop name as it appears in `/api/topology` (`stops[].name`), e.g. `Karlovo náměstí`; the app resolves it to its `area_key` itself; used for the first view and the 6 PMTiles range requests (the scaffold uses it only for those ranges); the kickoff message gives the value | `placeholders.md` (section 2), `openapi.yaml` (`/api/topology`) |

Names that are not in that list are local to the files named here:

| Placeholder | Filled from | Local to |
|---|---|---|
| `{event_day}` | the Prague date of `t_start` of the featured per-jam file, `YYYY-MM-DD`, for URL paths | `warm-urls.txt` |
| `{event_HHMM}`, `{event_HH}` | the 5-min marks and the hours of the featured event's window | `warm-urls.txt` |
| `{recorded_day}`, `{today}`, `{HHMM}`, `{t_mark}` | the clock, the manifest and `days[]` of the history index | `warm-urls.txt` |
| `{preset_target}`, `{preset_minutes}` | `GET /api/presets` (built from `presets.json`) | `warm-urls.txt` |
| `{asset_path}`, `{font_or_sprite_path}` | the built page | `warm-urls.txt` |
| `{replayed_line}`, `{card_line}`, `{dpp_line}`, `{limits_line}`, `{repo_url}`, `{mcp_url}` | fixed strings given in the file (sketch shorthand, not run-time values) | `design/phone-sketches.md` |
| `{title_prefix}`, `{lines_csv}`, `{held_10}` and the other template slots | the per-jam file, by the Better Stack writer | `betterstack.md` |
| `{last_ts}` | `manifest.json` | `schemas/lake.json`, `schemas/history.json` |
| `{stop_a}`, `{stop_b}`, `{stop_id}`, `{vehicle_id}`, `{line}`, `{name}`, `{ts}`, `{id}` | example slots only | the schemas, `openapi.yaml`, `mcp_tools.json` |

## To confirm before 9 Dec

- `schemas/lake.json`: the column types of `positions`, the columns of `_stats`, and the value types of the manifest keys other than `first_ts` and `last_ts`, against the lake (`DESCRIBE` on one hour of each table). Nullability of every column. The unit of `alerts.start` and `alerts.end` is no longer open: epoch seconds (MEASURED 3 Dec 2026).
- Alerts, still open: a poll that failed leaves no file, so an alert version that lived only during failed polls is missing from the lake (`detector.yaml`, `lead.alerts_table_note`). How the recorder stores alerts is no longer open: it was read from the recorder source on 3 Dec 2026 (VERIFIED from source).
- Manifest timestamps: answered by `conventions.md`, Times rule 4 (manifest strings pass through unchanged).
- `schemas/derived.json`: where the batch pass keeps the `lead` and jams-per-day counters is answered by `module-interfaces.md` (`derived/stats.json`).
- `chunks.md`, section "NOT IN SPEC, proposed": three small rules no decision covers.
- `openapi.yaml`: items marked `x-invented` (error body, 401 on admin routes, 202 on build, admin response bodies, evidence body, the answer of a CORE build to `?redo=`).
- `betterstack.md` and `severity.md`: the last section of each, "Open points for the owner".
- `openapi.yaml`: the form of the stop-area key (`area:` plus the smallest stop id of the area) and the field names `area_key` and `target_kind` are this contract's choice.
- `presets.json`: the two edge keys are resolved from the timetable at build time. The default of 30 minutes, the tie rule and the id and label patterns of the generated presets are proposed.
- `detector.yaml`: the list `open_points` (contract choices no decision states), among them the meaning of `jam_key` in a `tram_flags[]` item and the basis tag of the 600 s flag threshold.
- `schemas/derived.json`: the per-day field name `owners` of `jams_per_day` is this contract's choice. The decisions name only `jams_per_day_max`.
- Autopost: the limit of 12 owner jams on the busiest day is a design choice, UNMEASURED.
- `markets.geojson`: two pins are approximate.

## What is specified where

One line per file. If you look for a shape, a route, a number or a rule, start here.

| File | What it specifies |
|---|---|
| `contracts/README.md` | This index; the `samples/` rule; the rules that hold in every contract file; local placeholders; open points. |
| `contracts/openapi.yaml` | All routes and their tiers; path formats (`t`, `target`, `minutes`, `day`, `jam_id`) and the URL encoding rule; time-zone rules; errors (400, 404, 429, 503); rate limits; the compute pool; the closure response and cache key; the live vehicles file; events and the event bus; upload and admin routes; `/healthz`; `/api/stats` (with `lead`, `jams_per_day`, `jams_per_day_max`, `betterstack.breaker_tripped`). |
| `contracts/schemas/lake.json` | Lake tables `positions`, `stop_updates`, `alerts`, `_stats`; `manifest.json`; measured column types and id forms; the meaning of `first_ts`. |
| `contracts/schemas/derived.json` | `segment_graph.json` (`/api/topology`); `anomalies.parquet`; `demo_candidates.json`; `incidents.json` (Better Stack writer state); the `lead` and jams-per-day counters (`all`, `owners`); the `part_of` column; STRETCH tables `obs`, `segments`, `headways`; the evidence registry and the `evidence_id` rule. |
| `contracts/schemas/incident.json` | The per-jam file (`part_of`, `area`, `transitions`, `observed`, `forecasts`, `messages`, `official` with `match`, `outcome`, `first_seen`, `alert_start`, `lead_s` and `lead_min`, `betterstack`); `/api/incidents/live` (`jams` with `part_of`, `watch`, `no_signal`, `bus_stalled`, `tram_flags`); `/api/anomalies/{day}` (jam list with `part_of`, `door`, `gaps`, `partial`); `jam_id` and edge key patterns. |
| `contracts/schemas/history.json` | `/api/history/index`: bins, jam list, gaps, doors (CORE). |
| `contracts/chunks.md` | 5-minute chunk shape, integer scaling, the 600 s retention rule, how to rebuild a frame (no STANDING in replay: `openapi.yaml`, "Vehicle states"), hourly keyframes (STRETCH), who writes a chunk, rewinder tiers. |
| `contracts/cache-headers.md` | The Cache-Control of every route and static path. |
| `contracts/warm-urls.txt` | The paths to warm, and when. |
| `contracts/presets.json` | Closure presets: the two named edges, the resolve rule, the generate rule. |
| `contracts/markets.geojson` | Christmas market pins (decoration). |
| `contracts/capacity.yaml` | Rider-capacity proxy per mode; Snowdrift constants (spacing, storage, step, horizon, discharge, frames, acceptance tests); CORE and STRETCH forecast runs. |
| `contracts/mcp_tools.json` | The four MCP tools (STRETCH, S12). |
| `contracts/detector.yaml` | Detector signals E1 and E2, thresholds, states, guards, the bus flag (50 m, 2 h), the lone-tram flag `lone_flag` (600 s, never a jam), `part_of` (one incident per stop area: owner, tie rule, the 600 s window `part_of_window_s`, resolve 600 s after the owner is CLEARED, an owner that stalls again inside the window keeps its incident), `area` (derived from `part_of`), the featured rule, the lead rule and the recorder's alert facts, the feed-health rule, test vectors. |
| `contracts/severity.md` | The levels by queue and lines (minor 1 queued, major 2 to 4, critical 5 or more or 3 lines); `score = (1 + n_queued) x blocked_min` for ranking only; the one order; the Better Stack floor (always `major`); the day rule for autopost (12 or fewer, decided at M3, 13:45); door ranking. |
| `contracts/betterstack.md` | Better Stack calls, payloads, lifecycle, state file, guards, the one breaker rule, the day rule for autopost, the replay post, environment variables. |
| `contracts/load-test.md` | The CORE smoke test and the STRETCH k6 gate. |
| `contracts/placeholders.md` | The one placeholder list (section 2); the five lead-outcome wordings, the stop-match rule and the info line with both alert times (section 6; in the app only; the deck never shows or speaks anything about the open feed); the app's honesty strings (section 7). |
| `contracts/pitch.md`, `contracts/pitch.timeline.json` | The deck contract (outside-the-repo deck): honesty rules, Meet render rules, pacing, the 7-beat list, the `deck-data.json` shape, what the app owes the deck (Part B); the 60 s beat timing of the deck (B1 to B7) and the fallback files. |
| `contracts/design/` | Design tokens, MapLibre presets, the bulb sprite spec, the phone sketches. Prose: `docs/design/DESIGN.md`. |
| `contracts/conventions.md` | Times and offsets, epoch-second fields, coordinates (latitude first), id and label forms, names that differ on purpose. |
| `contracts/module-interfaces.md` | Python signatures and owners of every in-process call; the forecast write rule; `derived/stats.json`, `derived/featured.json`, `derived/detector_state.json`. |
| `contracts/design/map-api.ts` | The map's typed interface (`createMap`, `MapApi`, events). |
| `contracts/components.md` | One build spec per component (7.1 to 7.12; 7.10 removed): inputs, outputs, acceptance. Stack pins, component interfaces, full-lake builds, segment graph, phone performance budget. |
| `docs/SPEC.md` | The product, the tiers and estimates, the screens in words, the brief for the coordinator, the demo, the risks. It points to contracts and does not repeat them. |
| `docs/PRE-DAY.md` | The data pipeline and the work before the day (old section 5); the hosting plan, the cost table and the data path. |
| `docs/STRETCH.md` | All STRETCH detail, by S-row (S0a, S0c to S0f, S1 to S13). |
| `docs/SOURCES.md` | Every source and URL (old section 10), cited as `[src-N]`. |
