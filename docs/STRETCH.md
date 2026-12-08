# Fairy Lines: STRETCH (built only if the 14:45 checkpoint is green)

All STRETCH detail in one place. The tier table with agent-minutes is in `docs/SPEC.md` section 7; this file says what each row adds. Rows are in build order: S0a first, the last row is cut first. No CORE part reads the output of a STRETCH part. Component specs (7.1 to 7.12; 7.10 removed) are in `contracts/components.md`; each names its own STRETCH extras under the same S-numbers. Text marked "from the spec" was moved word for word from the tag `spec-v4-full`.

## S0: fuller forms of CORE parts

These five were CORE until the review of 3 Dec 2026. They were moved here so that CORE fits in about 875 agent-minutes (everything: about 1,240; estimates, `docs/SPEC.md` section 7). Each can be moved back by the owner; the cost is its figure in the tier table.

- **S0a. Incremental batch pass and `redo` (7.4, 7.6).** An hour the Pi uploads after a build gets its own pass: its chunks are built and the detector runs over it with the state carried from the hour before, skipping any jam that overlaps a live one. `POST /admin/build?redo=all` and `?redo=YYYY-MM-DD` run the batch pass again. CORE instead: a plain `POST /admin/build` processes every day not yet done, and runs a day again when its marker holds an older detector version; today's jams come from the live detector and today's chunks from the poller.
- **S0c. Snowdrift re-run (7.3).** For an open live jam the forecast is made again every 60 s and the newest one is stored next to the first. CORE instead: one forecast, made at `t_detect`.
- **S0d. WATCH (7.4, 7.8).** A tram at 60 % of the stall threshold (144 s) is shown on the map as a watch mark and listed in `watch[]`. It never reaches Better Stack. A look for the WATCH mark is needed only if S0d is built: it must be defined in `docs/design/DESIGN.md` and `contracts/design/bulb-sprite.md` before the mark is built. CORE instead: `watch[]` is always empty and no watch event is emitted.
- **S0e. List-only sheet without WebGL2 (7.9).** From the spec: "MapLibre 6 requires WebGL2 and throws `GPUInitializationError` without it. Then show the list-only sheet: open jams, Snowdrift numbers, the closure result and the doors as text. It must work inside Instagram, Facebook and Lens webviews." CORE instead: one line, "This browser cannot draw the map. Open the link in Chrome or Safari."
- **S0f. Desktop layout of the app (7.9).** The sheet as a fixed right column in a wide window. CORE instead: a wide window shows the phone layout.

## S1: rewinder extras (7.12)

Hourly keyframes `/chunks/v1/{day}/h{HH}.json.gz` (the chunk shape with `step_s` 60), a fourth speed, 600x, labelled "600× · 1 frame per minute", and a smooth drag preview from cached keyframes (target: vehicles drawn ≤ 1.0 s after dropping the handle). The whole-recording track and `GET /api/history/index` are CORE.

## S2: jump from a day's bulb to that day's worst jam (7.4, 7.9)

Jump from a day's bulb to that day's worst jam: 5 agent-min. For every day other than the featured one, the bulb also opens that day's worst detected jam in the rewinder (`door` in `/api/anomalies/{day}`), as section 6a of the spec describes. CORE instead: every bulb of the advent string picks its day, so tapping it opens that day in the rewinder, and only the featured door opens a jam (`{demo_event}`).

## S3: Better Stack extras (7.5)

Comments on an incident as a jam grows, a reopened jam shown as one card with a reopened incident, status reports with one neutral tile "Tram network (demo)" and a disclaimer (off by default, `BETTERSTACK_STATUS_REPORTS`), per-line tiles. On the card: comment entries, and the status-report link. Contract: `contracts/betterstack.md`.

## S4: feed-health heartbeat (7.5)

One ping to `BETTERSTACK_HEARTBEAT_URL` per 60 s while the feed is healthy.

## S5: bus counters beyond the one flag (7.4)

Counters only, never drawn: buses with no signal (no fresh position for 300 s) and data-quality counters. Buses are not drawn on the map (owner, 5 Dec 2026). The one flag (standing 2 h within 50 m) is CORE: listed, not drawn.

## S6: Snowdrift ladder and model against observed (7.3)

From the spec: "the ladder "if cleared in 10 / 20 / 30 / 60 min" and the line "model {n}, observed {m}"; the forecast greys out when the two differ by more than max(2, 40 %)."

## S7: observed baselines (7.2, 7.3)

`derived/obs`, `derived/segments.parquet` and `derived/headways.parquet` from the recording: observed p95 discharge instead of 1.5 x scheduled peak flow, and zone differences. Where they exist they replace the timetable figure and the screen says so. Step 3 of `POST /admin/build`. Shapes: `contracts/schemas/derived.json`.

## S8: API extras (7.4, 7.6)

Stored forecasts for past jams other than the featured one, and the evidence route `GET /api/evidence/{id}` with the button "Open evidence rows" on the incident card. Shapes: `contracts/openapi.yaml`, `contracts/schemas/derived.json`.

## S9: desktop panels and rails (7.9)

A left rail of verbs (Topology, Shared track, Closure, Incidents, History, MCP), the active panel in the right rail, a top strip for the counters, the badge and the network lamp, and the rewinder track across the bottom, with snapshot gaps drawn honestly as gaps. `GET /events?since={seq}` is polled every 2 s by these panels. From the spec:

**Panels (STRETCH S9; the MCP ticker below is STRETCH S12; none is read by a CORE screen).**
- **Closure panel.** The CORE closure lives in the app sheet (6a). The desktop panel adds the presets of `contracts/presets.json` as a list and the frames as a table: held trams, edges reached, lines hit and metres of queue per minute.
- **Shared-track panel (IP Fabric: hidden dependencies).** Click a stretch of tram cable: the panel lists the lines that share it and its scheduled trams per hour. The two reference stretches are those of section 3 (Snowdrift).
- **Network lamp.** One lamp in the top strip with its word beside it: emerald "clear" with no open jam, amber "watch" with a WATCH or a minor jam, a dark core with a ruby ring and "jam" with a major or critical one. **Incident list.** Every jam as a card of 6f in the right rail. The single card is CORE, in the app sheet.

## S10: map extras (7.8, 7.9)

- From the spec, map layer 4: "**Delay heat (desktop toggle, off by default).** Cable tints from `--cable` towards ruby by observed delay in the current window."
- Tram tails: two fading ghosts behind each tram spark, 4.5 px apart (`tramTailPx`), at every zoom. A replay chunk carries no bearing, so in replay a tail takes its direction from the tram's own movement. Measured on the mockups with tails on: 50 fps on the owner's iPhone at 380 trams (the bar is 30). If fps drops, tails go first.
- Twinkle (layer-level opacity under 3 Hz on lit bulbs only; each of the three phase groups cycles in 1.8 to 3.6 s).
- Not in S10 since 5 Dec 2026: the tram slide between fixes. It is CORE (`docs/SPEC.md` 6c, `docs/design/DESIGN.md`, "Fairy-light rules").

## S11: removed 5 Dec 2026. The pitch is a pre-built deck outside this repo; there is no `/pitch` route (7.10 removed).

## S12: MCP server (7.7)

From the spec: Read-only; every result carries a `modelled: true|false` flag per number. Four tools: `live_incidents` (no input; the body of `/api/incidents/live`), `explain_incident` (`jam_id`; the per-jam file plus a short human summary), `blast_radius` (`jam_id`; that jam's Snowdrift frames at now, +10, +20, +30, MODELLED, and its observed standing trams, REAL, kept apart) and `simulate_closure` (`target`, `minutes`, optional `at` in the `t` form; the closure response). No tool can cause a Better Stack write.

A remote MCP endpoint (streamable HTTP, read-only, rate-limited to 30 calls per minute per IP) on the API's own hostname, which anyone can add to Cursor. On the About panel of the app, from the spec: "the MCP URL ("add it to your Cursor"); this is where MCP lives for the audience." Tools: `contracts/mcp_tools.json`.

**MCP ticker (desktop).** When a tool call arrives (via `GET /events`), the map animates the same result and a small ticker shows the tool name and arguments. Stretch goal on desktop.

## S13: scaffold and deploy extras (7.1, 7.11)

More mocks than the four CORE ones, and the full k6 gate of `contracts/load-test.md` (ramps, thresholds, the run from one laptop that reproduces the venue NAT). The CORE check is the smoke test: 50 virtual users for 60 s over the warm list, zero unexpected statuses, `/healthz` under 100 ms.

## Optional add, not in the tier table: lone-tram flags in the rewinder (7.4, 7.12)

In CORE the lone-tram flag (`lone_flag` in `contracts/detector.yaml`) is live only: the batch pass stores no flags and the replay draws none (owner's decision, 3 Dec 2026). The optional add: the batch pass stores each flag (vehicle, position, start and end time) in a per-day file, and the rewinder draws the same small marker while the flag was up. Flags stay out of every jam counter, door and Better Stack call. Cost: about 10 agent-minutes (estimate). It is not in the STRETCH total; build it only after the S-rows the owner wants.
