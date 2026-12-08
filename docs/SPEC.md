## What this is, in plain words

**Fairy Lines** is a smart monitoring and digital twin platform for Prague's trams, drawn as strings of Christmas lights. When a tram gets stuck and others pile up behind it, Fairy Lines spots the jam, opens a real Better Stack incident by itself, and resolves it when the trams move again.

**Files.** This file is the product and the brief: sections 3, 4 and 6 describe the data, the architecture and the screens; section 7 is the brief for the coordinator agent (goal, constraints, definition of done, tiers, cut order). `contracts/` is the single source for shapes, routes, cache headers, thresholds, design tokens and the pitch; `contracts/components.md` holds one spec per component (7.1 to 7.12) with inputs, outputs and acceptance checks; `contracts/README.md` says what is specified where. `docs/PRE-DAY.md`: the data pipeline, hosting, cost and everything done before the day (old section 5). `docs/STRETCH.md`: all STRETCH detail. `docs/SOURCES.md`: every source, cited here as `[src-N]` (old section 10). The full pre-split text is the Git tag `spec-v4-full`.

# BRIEF: Fairy Lines (v4)

Build spec for a solo entry, built on the day by a Cursor Project, at "Build Something Merry", Cursor Prague Hackathon, Wed 9 Dec 2026, IP Fabric, Kateřinská 40 [src-1].

Markers: `[src-N]` = a source listed in `docs/SOURCES.md`; [MEASURED 29 Nov] = from a live feed sample that day; [MEASURED 30 Nov] = measured on the Pi or, where marked "bundle", in a Vite 8.4.0 production build with `gzip -9`; [UNKNOWN] = not verifiable; [UNVERIFIED] = stated by a research report and not checked; {computed} = a number the pipeline must print, never typed by hand. Every other number carries one tag: MEASURED, SOURCED, MODELLED (output of our queue model) or UNMEASURED (an estimate nobody has checked). `{demo_event}`, `{area_name}` and the like are filled on the day from the batch pass; the one list of placeholders is `contracts/placeholders.md`, section 2. Any other brace in this file is a path parameter or a field of the response named beside it (`{jam_id}`, `{t}`, `{day}`, `{n_queued}`, `{held_n}` and the like). `{first_ts}` is the first `snapshot_ts` in the lake (`first_ts` of the manifest), shown in Prague time; `snapshot_ts` is epoch seconds, so UTC [MEASURED 3 Dec 2026 on the lake].

**Ground rules that override everything below.** Solo. The whole app is built on the day (Wed 9 Dec 2026) by a Cursor Project: about 4-4.5 h net build inside 6.5 h wall time (kickoff 10:30, presentations 17:00). Before the day only these exist: the Pi recorder, the recorded data, specs and contracts, designs and design tokens, prompts plus the Cursor environment files (toolchain only), and the pitch deck (outside this repo). Every part is CORE or STRETCH: CORE is built first, STRETCH only if the 14:45 checkpoint is green, and no CORE part depends on a STRETCH part. The pitch is 60 seconds (final): a pre-built HTML deck (outside this repo, no app code, no API calls) shared as one Chrome tab over Google Meet, no Q&A, ending on a QR and a short URL to the public app. The Cursor Project builds no pitch, deck or `/pitch` route. Phones are the primary device. No visitor signs up.

---

## 1. Title + one-sentence pitch

Moved: not needed to build.

---

## 2. What makes it win

Moved: the mission-label rule is in docs/design/PRODUCT.md "Brand Commitments"; the DPP line is in contracts/design/phone-sketches.md sketch 8 and README.md.

---
## 3. The sharp question + honest limits

**Question:** "A tram is stuck. How soon do we know, which lines share its track, and how far back does the queue reach in 10, 20 and 30 minutes?"

**Real (measured; a jam's evidence is the `observed[]` rows of its file):** vehicle positions and stop-level delays from Golemio GTFS-RT (recorded since {first_ts}, live on 9 Dec), the daily PID GTFS, the tram jams the detector finds live and in the recordings by the same rules (`contracts/detector.yaml`), the open feed's alert timestamps, the recorder's gap list and the Better Stack responses. The twin sees that trams stand, not why: it names no cause.

**Modelled (every on-screen number carries a MODELLED chip):** the Snowdrift and the "Block the track here" fast-forward (component 7.3), and Capacity per vehicle (`contracts/capacity.yaml`; every proxy drives a MODELLED chip). A block is a scenario the visitor chose, not something that happened. The twin counts trams, never people.

**Other limits to say out loud:**
- GTFS-RT delay is the operator's own estimate, not ground truth. Only delays at stops already passed count as observed (component 7.2).
- No vehicle occupancy exists in the feed: 0 mentions in the API spec and none in a live sample [src-8].
- **Who is watched.** Trams in full. Buses and trolleybuses get one flag (standing 2 h within 50 m, CORE, listed, not drawn) that never opens an incident. A lone tram is never a jam: after 10 min standing with no queue behind it, it gets one small map marker (lone-tram flag, CORE, live only) and nothing else. Metro and trains are display only (component 7.4).
- History starts at {first_ts}, on 30 Nov 2026. There is no earlier baseline.
- Read-only by design: the twin never writes to any transit system.
- **Better Stack writes are guarded.** Automatic posting is off and dry-run is on until the owner switches them. If a call fails the card says "Better Stack call failed: HTTP {code}" or "DRY RUN, not sent". Never a fake id. **Past days are replayed detections.** They carry `REPLAYED DETECTION` and "Our detector would have fired at {t_detect}. No Better Stack incident existed then." One exception: the featured event is posted once, tagged `[REPLAY {event_date}]`. Recorder gaps are drawn as gaps and stillness is never bridged across one.
- **Lead over the open feed.** Detector fire time against the open feed's own timestamp of the first version with the alert, minus 60 s as a margin; the one rule and its five outcomes: `contracts/detector.yaml`, `lead`, and `contracts/placeholders.md`, section 6. It is in the app only: the deck shows and speaks no lead. Never "before DPP knew".

Faked data is never presented as genuine. The deck is a scripted illustration made before the day: the voice never says 'live' over it, a replay is labelled as a replay, and a drawn Better Stack card is marked 'Illustrative'. Rules: `contracts/pitch.md`.

---
## 4. Architecture + components with interfaces

```mermaid
flowchart LR
  subgraph Sources
    G[Golemio GTFS-RT<br/>pid_feed.pb + alerts.pb<br/>one shared API key]
    S[PID_GTFS.zip daily]
  end
  subgraph Pi[Raspberry Pi, always on, private]
    REC[recorder<br/>raw .pb.gz + hourly Parquet]
    HB[Uptime Kuma push alert]
  end
  subgraph Render[Render, frankfurt: the app behind the QR]
    RWEB[static site fairylines-web<br/>Vite build, fonts, sprites, prague.pmtiles]
    subgraph RAPI[web service fairylines-api, 20 GB disk]
      LAKE[(Parquet lake + DuckDB<br/>/var/data)]
      POLL[single live poller<br/>1 req / 10 s]
      DET[detector step<br/>trams, flags, feed health]
      BATCH[batch pass<br/>chunks + per-jam files]
      SIM[Snowdrift engine<br/>forecast + closure]
      BSW[Better Stack writer<br/>one task, guards]
      API[API<br/>cacheable GETs, chunks, live file]
      MCP[MCP server, STRETCH<br/>4 tools, read-only]
    end
  end
  BS[Better Stack<br/>incidents]
  CUR[Cursor / any MCP client]
  PHONE[Audience phones<br/>QR → /]

  G & S --> REC
  REC --> HB
  REC -- scp -s seed 7-8 Dec, then PUT per hour --> LAKE
  G -- 1 poll per 10 s, same key --> POLL
  POLL --> LAKE
  POLL -- every poll --> DET
  LAKE --> BATCH
  BATCH -- same step function --> DET
  DET -- jam events --> SIM & BSW
  BSW -- create, resolve --> BS
  DET & BATCH & SIM --> API
  API --> MCP --> CUR
  PHONE --> RWEB
  RWEB -- same-origin rewrite of /api/*, /chunks/*, /live/*, /manifest.json, /events --> API
```

**Stack.** Python 3.12, FastAPI, DuckDB over Parquet, numpy for the Snowdrift engine; Vite, React, TypeScript, MapLibre GL JS with a self-hosted PMTiles basemap, Tailwind; no animation library. **No deck.gl, no Motion, no map wrapper library, no 3D.** Every effect is a native MapLibre layer and every asset is self-hosted on the same origin. Exact pinned versions: `contracts/components.md`, "Stack and versions".

**Components.** Each is CORE or STRETCH; no CORE part reads the output of a STRETCH part. Interfaces, inputs, outputs and acceptance checks are in `contracts/components.md` ("Component interfaces" and 7.1 to 7.12); S-rows are the STRETCH rows of section 7.

**Where the detail lives.** Routes, tiers and response shapes: `contracts/openapi.yaml` and `contracts/schemas/`. Cache headers: `contracts/cache-headers.md`. Lake columns and time-zone rules: `contracts/schemas/lake.json`. Thresholds and test vectors: `contracts/detector.yaml`. Severity: `contracts/severity.md`. Full-lake builds (`POST /admin/build`), the segment graph, rate limits and the compute pool: `contracts/components.md`.

**Live and recorded.** One clock, two modes, one schema.
- LIVE (default in the app) reads a single server-side poll of `pid_feed.pb` every 10 s by Render's one poller, decoded into exactly the same columns as `lake/positions` and `lake/stop_updates`. REPLAY reads the 5-min chunks at any recorded moment (CORE: 1x, 10x and 60x; STRETCH: 600x) and drives the advent doors. The detector, the Snowdrift engine and the map never know which mode is on.
- A vehicle does not move on every poll (fix intervals: component 7.4). In both modes a tram slides to each fresh fix one update behind and is never drawn ahead of its last fix (`docs/design/DESIGN.md`, "Fairy-light rules"). Replay never bridges a recording gap: at a gap the vehicles are cleared and the gap is hatched.
- **Vehicle states (the one list; sections 6 and 7 use these names).** MOVING: the default. STANDING: standing or dwelling, and not in a jam (a drawing rule, live map only, not detection; the rule and its numbers: `contracts/openapi.yaml`, "Vehicle states"). STALLED: a tram in `members[]` of an open jam, or in `observed[].vehicles` of an opened past jam. NO_SIGNAL: no fresh fix for 300 s, drawn where it was last heard (live: `no_signal[]` in `/api/incidents/live`; replay: not drawn; trams only, in CORE; S5 only counts buses with no signal). The bus flag STALLED (`bus_stalled[]`, listed, not drawn) is a flag on a bus, not a fifth state; nor is the lone-tram flag (`tram_flags[]`, one small marker).
- The timetable is the CORE baseline: scheduled departures and scheduled trams per hour on each edge come from the day's PID GTFS. Observed baselines from the recording (`derived/segments`, `derived/headways`) are STRETCH (S7); where they exist they replace the timetable figure and the screen says so. The same detector step runs live and over the recording, so a past detection follows the same rules as a live one (the one stated difference, guard G1, is in component 7.4).
- If two Golemio polls fail in a row, the clock badge switches to REPLAY at the last recorded hour; after 40 s without new data the UI says "last update 40 s ago" and never shows stale numbers as live. While the feed is unhealthy (the feed-health rule, `contracts/detector.yaml`) the detector opens nothing and resolves nothing.

**Golemio key budget.** Golemio allows one API key per user, so the Pi recorder and Render's poller share it. The limit is "20 requests per 8 seconds" per key (`docs/PRE-DAY.md`). Render: one poller process (never one per worker or per visitor), `pid_feed.pb` every 10 s plus `alerts.pb` every 60 s. On 429 or 5xx Render backs off exponentially, honours `Retry-After` and waits at least 30 s before retrying, so the recorder always has priority; phones never call Golemio.

**Hosting: Render serves the app.** The audience opens it from the QR in the deck; the app is at the root of `https://fairylines.app/`. A static site (`fairylines-web`) and one API service with a 20 GB disk (`fairylines-api`, `frankfurt`) share one origin through static-site rewrites, on the short domain `fairylines.app`. Rules the build must keep: every visitor read is a cacheable GET with an explicit Cache-Control; no accounts, cookies, sessions or per-visitor ID; no SSE or WebSocket to phones (they poll a small live file every 10 s); one Golemio poller, never one per worker or visitor. Once the short domain is attached, `/go` answers a 301 redirect to `/` (see `docs/placeholder-checks.md` check 3) (one rule, so old links still work); nothing links to it. Static-site rules in order: the rewrites of `/api/*`, `/chunks/*`, `/live/*`, `/manifest.json`, `/events`; then the 301; the SPA rule `/*` to `/index.html` last [UNVERIFIED until the Monday check: first match wins, query string kept]. The build has no file or folder named `go`. A disk means one instance and a few seconds of downtime on every deploy, so **no deploys, Blueprint syncs, plan changes or restarts from before the presentations until the QR window closes**. Plans, the cost, the data path from the Pi and the reasons: `docs/PRE-DAY.md`.

---

## 5. Data pipeline

Moved to `docs/PRE-DAY.md` (sources, the recorder, the lake, the seed to Render, the work done before 9 Dec). The lake holds `positions`, `stop_updates`, `alerts`, `_stats` and `manifest.json`; there is no `rss` table [MEASURED 3 Dec 2026 on the lake].

---

## 6. Main screen + interactions

**Two surfaces, one app, one data source.** (1) **Phone, the app at `/`**: the primary product, opened from the QR by about 50 people at once. (2) **Desktop**: the app in a wide window shows the phone layout (CORE); the fixed right column (S0f) and the rails and panels (S9) are STRETCH. **Tiers.** Every element below is CORE or STRETCH; "row n" and S-numbers are the CORE and STRETCH rows of the tier table in section 7. STRETCH is built only if the 14:45 checkpoint is green, and no CORE element reads a STRETCH one. The counters and the LIVE / REPLAY badge are CORE and sit in the app, so they need no desktop rail.

### 6a. Phone screen (the QR experience, primary product)

Opened from the QR at the app root `/`, which serves the phone page directly (no redirect, no shortener). It answers one question: "Is a tram jam on right now, and how far will the queue reach?" No sign-up; state lives in the URL. Everything in 6a is CORE (row 16) unless a bullet says STRETCH.
- **Answer before map (CORE).** First paint (≤ 300 ms after HTML) is a dark skeleton plus the bottom sheet. The open jams come from one cached JSON (`GET /api/incidents/live`), shown as soon as it arrives. MapLibre loads in a separate dynamic chunk and fades in behind the sheet.
- **Sheet (CORE).** Custom CSS, three states cycled by tapping the sheet header (a 56 px target, not only the handle bar) or by a plain swipe up or down on it (one step per swipe, still no drag physics): Peek 132 px (the status line: the worst open, not CLEARED, jam, or "No tram jam right now"), Half 48dvh, or 60dvh once a block is set or in REPLAY (the hero, the Snowdrift row, the incident card of 6f, the closure slider, and the row "Block the track here" pinned to the bottom edge), Full 88dvh (the door bulbs (a tap opens that day in the rewinder), the rewinder of 6e, the counters, About). `touch-action:none` on the header only; the sheet body is the one scroller (`touch-action:pan-y`), `100dvh` layout, `env(safe-area-inset-bottom)` padding.
- **Hero (CORE).** With a jam open, the worst open jam (highest severity) is the one hero of the first screen: its stop names `{stop_a} → {stop_b}` in 32 px, `{n_queued}` in gold at `--fs-hero` with "trams queued" under it, then one line with the badges of `lines`, `{blocked_min}` min blocked and the severity word. Other open jams are single 56 px rows; tapping one selects it (text-colour ring on the map). With no jam open the hero reads "No tram jam right now" with `{trams_now}` in gold and "trams live", followed by the rows "Replay {demo_event}" (the featured door) and "Block the track here: {preset_label}". Tap targets ≥ 56 px, body ≥ 17 px, nothing hover-only.
- **Jams here since {first_day} (CORE).** In a jam's Half sheet, between the hero and the Snowdrift row: one dot per recorded jam of this stop area (history marks with the same `area_name`); tapping a dot opens that jam (long form: component 7.9).
- **Snowdrift row (CORE).** Titled "Snowdrift (blast radius)". Three cells, `+10`, `+20`, `+30`, each with held trams and metres of queue from the forecast frames of `/api/incident/{jam_id}`, under the MODELLED chip; the line below reads `OBSERVED · {n} trams stuck`. On the map the queue is one ice-blue line with the same three labels (6d). The "if cleared" ladder and the model-against-observed line are S6.
- **Block the track here (CORE).** Tap a tram stop bulb (the whole stop, both directions), a stretch of tram cable (one direction), or the pinned row with a preset from `GET /api/presets` (built from `contracts/presets.json`). Tap order: a stop bulb within 20 px blocks it; else a stuck tram or jammed stretch within 20 px selects that jam (as its row and 'Show on map' do); else bare wire within 10 px blocks it (long form: component 7.9; fallback if cut: only the jam row selects). One GET, `/api/closure/{t}/{target}/{minutes}`, returns 61 one-minute frames. Four chips set the block length (10, 20, 30 or 60 min; 30 by default) and the slider (0 to 60 min) only picks a frame in the browser. The map draws the block (6c, item 6) and the Snowdrift at the slider minute. The sheet shows `{held_n}` in gold with "trams held at +{m} min", then lines hit and metres of queue, under the MODELLED chip. `queue_m` reads in m below 1,000, in km with one decimal from 1,000. The model draws a line and numbers, never a vehicle. The primary button "Switch it back on" clears the block. The scenario is in the page URL.
- **Truth and counters (CORE).** A "LIVE · {N} s ago" stamp; after 40 s without data it turns to "last update {N} s ago" and never shows stale numbers as live. With `t` in the page URL the stamp is the badge `REPLAY · {day} {hh:mm} · {speed}×` with a "Back to live" button (6e). The MODELLED chip sits on every forecast number and beside the ice-blue line whenever one is drawn. The counters are one row in the Full state, from `/api/stats` and `/manifest.json`, all {computed} (the list and the median-lead line: `contracts/design/phone-sketches.md`, sketch 8).
- **No WebGL2.** MapLibre 6 requires WebGL2 and throws `GPUInitializationError` without it [src-9]. CORE: the sheet shows one line, "This browser cannot draw the map. Open the link in Chrome or Safari." The list-only sheet is S0e.
- **Vehicles on the phone.** CORE: trams only, from the city-wide `/live/latest.json.gz` file every 10 s; metro is a faint line, buses are not drawn. Looks and motion: `docs/design/DESIGN.md`, "Fairy-light rules".
- **About panel (CORE).** At the bottom of the Full state: "Built today by Cursor agents", the DPP line (`contracts/design/phone-sketches.md`, sketch 8; README.md keeps that exact line if it is rewritten), the repo link and the limits line "The queue forecast is MODELLED from the timetable and live delay. Dispatcher actions are not modelled." The MCP URL is S12.
- **Performance budget (CORE).** Total JS ≤ 620 KB gz, first view ≤ 1.2 MiB; the other limits and the measurements: `contracts/components.md`, "Phone performance budget".

### Christmas layer (build in this order)

1. **Advent bulbs and day picker (30 Nov to 9 Dec).** In the Full state, a sideways string of 10 bulbs on one cable (56 px apart, day number beneath; bulb states: `contracts/design/phone-sketches.md`). A door is a bulb, not a box. Every bulb picks its day: tapping it opens that day in the rewinder (6e; CORE, row 16). A door is a deep link into the rewinder, `/?t={t}&jam={jam_id}&x=60`: that day's worst REAL detected owner jam by `contracts/severity.md` (the `door` field of `/api/anomalies/{day}`), playing at 60x with its card of 6f. Door 1 says "Partial day (recording began {first_ts})"; door 10 is today: the live view, or today's worst jam so far. The caption and the no-jam line: `contracts/design/phone-sketches.md`, sketch 5; gaps show as gaps. CORE: the featured door `{demo_event}` (row 14). STRETCH (S2): the jump from any other day's bulb to that day's worst jam.
2. **Market pins (CORE, part of the map).** One plain flat pin per market from `contracts/markets.geojson` (`id, name, lat, lon`), name label from zoom 13.5. Decoration only: not selectable, never gold, no data behind them.
3. **Festive styling (CORE)** is the base layer under all of these: Prague at night strung with glowing fairy lights (`docs/design/DESIGN.md`, "Fairy-light rules").

**Not building:** any game or leaderboard; falling particles of any kind (Snowdrift is only the name of the queue forecast); stage sync to phones (the QR appears only at the end of the deck); any visitor action that writes to the server.

### 6b. Pitch. Not part of the app: a pre-built deck (`contracts/pitch.md`).

### 6c. Desktop app (map CORE; rails and panels STRETCH)

**Layout.** A full-bleed dark map. CORE: a wide window shows the app's phone layout, with the clock badge (`LIVE {hh:mm:ss}` or `REPLAY · {day} {hh:mm} · {speed}×`) and the counters. STRETCH: the sheet as a fixed right column (S0f); rails, panels, a top strip and a bottom rewinder track (S9, `docs/STRETCH.md`).

**Map layers (MapLibre only; PMTiles basemap restyled from Protomaps `namedFlavor("black")` with about 10 colours overridden from the tokens).**
1. **Strings.** Every tram route shape as a thin wire with a warm glow; metro as a faint line; no bus cable. Values: `contracts/design/maplibre-presets.json`.
2. **Bulbs.** Every tram stop (the platforms sharing a stop name) as a gold bulb, with small dim filler bulbs between stops; minor stops hide at low zoom. Values: the same file.
3. **Vehicles.** A GeoJSON source updated once per feed tick; trams only (about 300 to 400), each a small white spark, sliding as section 4 (tails: STRETCH S10). Four looks, one per vehicle state of section 4, told apart by shape and never by colour alone (shapes and sizes: `contracts/design/bulb-sprite.md`). CORE: a tram with the lone-tram flag gets one small marker (threshold in the same file); a flagged bus is not drawn. The mark never opens an incident.
4. **Delay heat.** STRETCH (S10), `docs/STRETCH.md`.
5. **Market pins.** As in the Christmas layer, item 2.
6. **Jam and Snowdrift overlay.** A jam (open, or an opened past jam) shows the stretch between its two stops red, with the observed stalled trams as red bulbs (REAL). A closure of a stop shows every bulb of that stop dead and the cables leaving it dashed. A closure of a stretch shows only that one dashed cable and no dead bulb. Each of the three shows the Snowdrift as one ice-blue line along every edge the modelled queue reaches, in three widths with the printed labels `+10 +20 +30` (MODELLED). The selected jam carries a text-colour ring. As a time-lapse its frames play in order, `--d-snowdrift` each, one thing moving at a time: (1) the tram stops and its stretch goes red (REAL: recorded positions); (2) the trams queued behind it take the stalled mark (REAL); (3) the ice-blue line grows upstream across every line sharing the track, in three steps, each dropping its label (MODELLED).

Tiers: layers 1, 2, 3, 5 and 6 are CORE (row 15), with the tram slide (the bar is 30 fps: component 7.8). STRETCH (S10): tails, twinkle, layer 4.

Panels, the network lamp and the MCP ticker are STRETCH (S9, S12): `docs/STRETCH.md`.

### 6d. Design tokens

Agents take every colour, size and duration from `contracts/design/` (`tokens.css`, `tokens.ts`, `maplibre-presets.json`, the bulb sprite spec, the phone sketches) and never invent design values. Rules and reasons: `docs/design/DESIGN.md`.

### 6e. History rewinder (`/?t=…`, REPLAY)

One clock for the whole app. With no `t` in the page URL the app is LIVE; with `t` it is REPLAY at that recorded moment, and the same map, sheet and cards draw from recorded files. Page URL: `/?t={t}&jam={jam_id}&x=60` (API calls stay path-keyed). The badge reads `REPLAY · {day} {hh:mm} · {speed}×` whenever `t` is set, beside a "Back to live" button that removes `t` from the URL.

**CORE (rows 12-13), across every recorded day.**
- **Day picker.** The ten advent bulbs (30 Nov to 9 Dec); tapping any one opens that day (built in row 16).
- **Whole-recording track.** One 56 px row over the whole recording since `{first_ts}`, in 5-min bins, drawn from one file, `GET /api/history/index` (≤ 25 KB): a bar per bin, a mark per jam, gaps hatched. Tapping it sets the day and the time.
- **Day track.** One day wide, a 56 px row in the Full state of the sheet, in 5-min steps. The handle snaps to a step, and each step loads one chunk, `/chunks/v1/{day}/{HHMM}.json.gz`. **Play.** Play, pause and three speeds: 1x, 10x, 60x. The next chunk is fetched ahead (at 60x the next 2). At the live edge playback stops and the app returns to LIVE. In REPLAY the Half sheet (60dvh) carries this 'Time of day' track and Play; the whole-recording track and doors stay in Full.
- **Jam marks.** One mark per jam of the day from `GET /api/anomalies/{day}`, from `t_start` to `t_clear`: Tapping a mark moves the handle to `t_detect` and opens the jam. **Gaps.** Hatched on the track from `gaps[]` in the same response; inside a gap the map shows no vehicles. The look of a mark and the two gap strings: `contracts/design/phone-sketches.md`. Never bridge stillness across a gap: a vehicle seen before a gap is not drawn as standing through it.
- **An opened jam.** From `GET /api/incident/{jam_id}`: the map marks the trams of `observed[]` for the handle's minute (REAL, `OBSERVED · {n} trams stuck`) and the sheet shows the card of 6f. Forecast frames are stored only for the featured event `{demo_event}`: there the ice-blue line is drawn under `MODELLED · forecast as computed at {asof}`. Every other past jam shows its observed trams only, with no ice-blue line.

**STRETCH, none read by CORE (`docs/STRETCH.md`).** S1: hourly keyframes, a fourth speed (600x) and a smooth drag preview. S2: the jump from another day's bulb to that day's worst jam. S8: stored forecasts for past jams other than the featured one.

### 6f. Incident panel (Better Stack)

One card per jam, drawn only from `GET /api/incident/{jam_id}`. Every line is a stored field; the card never shows an id that Better Stack did not return. CORE in the app (the selected jam, Half state): one plain sentence per state plus "Open in Better Stack" (exact strings: `docs/design/DESIGN.md`, "Incident card"). The button is shown only when `betterstack.url` is not null and the mode is live (`contracts/betterstack.md`); a replay incident has no public page and the button is hidden. The Better Stack id and status, the created stamp, `{lead_outcome}` and the `FEED {alert_seen} · ALERT START {alert_start}` line sit under its collapsed "Details" row; so do the dry-run lines ("DRY RUN, not sent" and the title that would have been sent) and the failure lines ("Better Stack call failed: HTTP {code}" and the raw error). The chip `REPLAYED DETECTION` sits above every card with `mode: replay`. STRETCH (S9): the desktop list of all jams.

A cleared owner jam stays in `/api/incidents/live` and the sheet for 15 min after CLEARED (resolve hold plus 5), titled 'Jam cleared' once resolved (long form: component 7.9).

A jam with `part_of` set shows one line instead of its own incident lines: `part of #{incident_id}` (the owner's incident). In dry run or after a failed call it reads `part of {owner from_name} → {owner to_name}` with the dry-run or failure wording of the owner's card.

`{lead_outcome}` is one of the five stored strings of `contracts/placeholders.md` (section 6), shown in the app only; under it the app shows `FEED {alert_seen} · ALERT START {alert_start}` (`contracts/placeholders.md`, section 6). The card says "open feed" and never names the operator. Under the card, CORE: one line of detector facts, the create and resolve entries of `messages[]` and the button "Show on map" (the exact lines: `contracts/design/phone-sketches.md`, sketches 3, 6 and 7). STRETCH (S3): comment entries on growth, a reopened jam shown as one card, and the status-report link. STRETCH (S8): the button "Open evidence rows".

---

## 7. Brief for the orchestrator

The build runs as a Cursor Project in the `fairylines` repo. "The coordinator doesn't write code itself. It plans the work, delegates it to agents that write the code, and brings the finished work back to you to check." It creates agents "running as many in parallel as the work needs", on Cloud Agents [src-6]. This section is the coordinator's brief: it decides staffing and merges; this document says what must be true at the end, component by component, and fixes one order.

**First rule: the app path first.** (1) live map: rows 1, 2, 10, 15, 19; (2) featured replay: rows 3, 4, 6, 11, 14; (3) detection card: the per-jam file of rows 6 and 10, shown in the app (row 16); (4) replay post to Better Stack: row 9; (5) Snowdrift: row 7; (6) one closure preset: row 8. Then rows 5, 12, 13, 16 and 17.

**Goal.** By the end of the build on Wed 9 Dec 2026, before the presentations, a public app on Render, at the short custom domain, that (1) shows every Prague tram live in the app and lets about 50 phones at once block a stretch of track and slide 0-60 min ahead, (2) detects tram pile-ups by itself, draws Snowdrift at +10, +20 and +30 min, and opens and resolves a real Better Stack incident behind guards, and (3) rewinds the whole recording since `{first_ts}`.

**Two tiers.** Every component below is CORE or STRETCH, under the ground rules at the top. STRETCH rows are in build order: S0a is built first and the last row is cut first. CORE is never cut and is not replaced by a mock. S0 holds the fuller forms of five CORE parts, moved out of CORE so that CORE fits the day; each S0 row names what CORE does instead. Every figure in the table is an estimate; nobody has built any of this. If the 14:45 checkpoint is red, the first cut is the map tap of the tap order (6a; fallback written there), then the "Jams here since" row.

| # | Component | Tier | Agent-min (estimate) | Spec |
|---|---|---|---|---|
| 1 | Scaffold, fixtures, mocks for every CORE GET route that web/ calls | CORE | 35 | 7.1 |
| 2 | Ingest (timetable, lake read) | CORE | 35 | 7.2 |
| 3 | Segment graph (platform pairs, lines, length, storage) | CORE | 25 | 7.3 |
| 4 | Tram detector (shared step function: E1, E2, guards, lone-tram flag) | CORE | 50 | 7.4 |
| 5 | Bus flag (2 h within 50 m), listed only; lone-tram flag (10 min), one small map marker | CORE | 15 | 7.4 |
| 6 | Batch detector pass over the lake + per-jam files + history index (`area_name` on every mark) | CORE | 45 | 7.4 |
| 7 | Snowdrift engine (forecast at detection: now, +10, +20, +30) | CORE | 55 | 7.3 |
| 8 | Closure endpoint + slider | CORE | 30 | 7.3, 7.9 |
| 9 | Better Stack: create, resolve, one incident per stop area (`part_of`), guards (one breaker rule), honest failure card; replay: create then resolve | CORE | 35 + 5 = 40 | 7.5 |
| 10 | API (CORE endpoints, cache headers) | CORE | 45 | 7.6 |
| 11 | Chunk builder (5-min chunks of trams, one row per changed position) | CORE | 25 | 7.6 |
| 12 | Rewinder backend, all days (history index, day lists, per-jam files) | CORE | 30 | 7.6, 7.12 |
| 13 | Rewinder frontend (day picker, whole-recording track, day track, play; Time of day track on the replay Half sheet) | CORE | 45 + 15 = 60 | 7.12 |
| 14 | Replay proof of `{demo_event}` (the featured door) + stop-area headline | CORE | 15 | 7.4 |
| 15 | Map of trams | CORE | 55 | 7.8 |
| 16 | Phone app (every advent bulb picks its day); tap-a-jam 20, "Jams here since" row 40, cleared-jam rule and km 15 | CORE | 30 + 75 = 105 | 7.9 |
| 17 | Counters (with jams and median lead) + LIVE/REPLAY badge | CORE | 15 | 7.9 |
| 18 | (removed 5 Dec: the pitch is a pre-built deck, not built here) | - | 0 | - |
| 19 | Render deploy + smoke test | CORE | 20 | 7.11 |
| | **CORE total** | | 650 - 45 + 95 = 700 component work + 175 integration and bug-fixing (25 %) = **about 875** | |
| S0a | Incremental batch pass for hours uploaded after a build, and `?redo=`. CORE: a build processes every day not yet done or done with an older detector version; today's jams come from the live detector | STRETCH | 20 | 7.4, 7.6 |
| S0c | Snowdrift re-run every 60 s for an open live jam. CORE: one forecast, made at detection | STRETCH | 10 | 7.3 |
| S0d | WATCH state (event, `watch[]`, map mark). CORE: `watch[]` is always empty | STRETCH | 10 | 7.4, 7.8 |
| S0e | List-only sheet for browsers without WebGL2. CORE: one line of text | STRETCH | 10 | 7.9 |
| S0f | Desktop layout of the app (sheet as a fixed right column). CORE: the phone layout | STRETCH | 5 | 7.9 |
| S1 | Rewinder extras: hourly keyframes, 600x, smooth drag | STRETCH | 30 | 7.12 |
| S2 | Jump from a day's bulb to that day's worst jam | STRETCH | 5 | 7.4 |
| S3 | Better Stack extras: comments on growth, reopen, status reports, per-line tiles | STRETCH | 10 | 7.5 |
| S4 | Feed-health heartbeat | STRETCH | 5 | 7.5 |
| S5 | Bus counters beyond the one flag (no signal, data quality) | STRETCH | 5 | 7.4 |
| S6 | Snowdrift ladder "if cleared in 10/20/30/60" + model-vs-observed | STRETCH | 15 | 7.3 |
| S7 | Observed baselines (p95 discharge) and zone differences | STRETCH | 20 | 7.2, 7.3 |
| S8 | API extras (stored past forecasts, evidence routes) | STRETCH | 25 | 7.4, 7.6 |
| S9 | Desktop panels and rails, shared-track panel, network lamp | STRETCH | 30 | 7.9 |
| S10 | Map extras (tram tails, twinkle, delay heat) | STRETCH | 25 | 7.8, 7.9 |
| S11 | (removed with row 18) | - | 0 | - |
| S12 | MCP server (local, then remote) | STRETCH | 30 | 7.7 |
| S13 | Scaffold and deploy extras: more mocks, the full k6 gate of `contracts/load-test.md` | STRETCH | 25 | 7.1, 7.11 |
| | **Everything** | | CORE 875 + STRETCH 280 component work + 84 integration (30 %) = 364; in all **about 1,240** | |

**Schedule (Wed 9 Dec; kickoff 10:30, presentations 17:00; every clock time below is an estimate).** The day has about 4-4.5 h net build inside 6.5 h wall time. One serial chain sets the clock, and more agents cannot shorten it: skeleton → detector and batch pass (written side by side against `contracts/detector.yaml` and its test vectors, then joined on fixtures) → deploy → batch pass inside Render, run twice. The chunk builder and the `POST /admin/build` shell go into the first wave, and the first Render build is chunks only.
- **M0 11:00** skeleton on `main` (7.1). **M1 12:00** real vehicles on the public URL, chunk build running. **M2 13:00** batch pass no. 1 running on the real lake. **M3 13:45** real past jams exist; Yevhenii confirms `{demo_event}` and decides autopost (`contracts/betterstack.md`, section 8.1); phone check at real count (`contracts/components.md`). **M4 15:30** feature freeze. **M5 16:00** final deploy, then the one replay post, then `warm.sh`; smoke test passed. **M6 16:30** hard freeze at 16:30; Yevhenii runs the deck twice on Meet (60 s each) and scans the QR from a second device; no deploys after 16:30. **GO/NO-GO 13:00.** Green = M1 and M2 are both true. If red, STRETCH is closed for the day at once, and every free agent joins the serial chain. **GO/NO-GO 14:45 (15:00 at the latest).** Green = on the public URL `{demo_event}` replays end to end (vehicles, detection mark, Snowdrift frames, incident card), the closure slider works for one preset, and the rewinder moves along the whole-recording track into one past day. Green starts STRETCH at S0a. Red means no STRETCH: agents finish CORE. **Freeze 15:30.** After it only timing fixes, the numbers audit, the warm list and the smoke-test script change.

**Hard constraints.**
- Everything except the items in `docs/PRE-DAY.md` ("Before 9 Dec") is built on the day, in about 4-4.5 h net build inside 6.5 h wall time. The spec, `contracts/`, `contracts/design/`, `samples/`, the recorded lake and the Render placeholder services already exist. `docs/SPEC.md` (this file), `contracts/` and `docs/STRETCH.md` are the spec; where they differ, `contracts/` wins. `contracts/` is frozen: no edits on the day. `{demo_event}` and every other placeholder is filled at run time from the batch pass, never typed into a file.
- The deck lives outside this repo. Do not build `/pitch`, a deck, a QR or any pitch code. Build only Part B (section 11) of `contracts/pitch.md`. The app is served at `/`; `/go` is only a 301 redirect.
- Cloud agents cannot hold the full lake: the repo carries `fixtures/` built from `samples/`; full-lake builds run inside the Render service (`POST /admin/build`).
- Stack and versions exactly as `contracts/components.md`; design values only from `contracts/design/`.
- Render config as section 4 and component 7.11: one API instance with a disk, one static site, same origin, cacheable GETs, one Golemio poller on the shared key.
- Phones are the primary device; no accounts, no cookies, no per-visitor ID.
- **Cursor Project cautions.** An agent that starts on the default branch may boot from the commit recorded in the active Build, not from the latest `main`: confirm that an agent started after M0 sees the skeleton (the staleness setting: `docs/PRE-DAY.md`, "Before 9 Dec"). The install step holds the toolchain only, so after M0 every agent runs `uv pip install -r requirements.txt` and `npm ci` itself. The coordinator merges small and often, and if the Project stalls Yevhenii starts agents by hand, one per sub-section below.

**Definition of done (all observable on the public URL).**
1. `https://{custom-domain}/` on a mid-range Android over 4G shows the map of every tram and the incident list within 3 s.
2. The detector runs on every 10 s poll and over the whole recording: `{demo_event}` is in `/api/anomalies/{day}`, and its `/api/incident/{jam_id}` file has `mode: replay`, Snowdrift frames at +10, +20 and +30 under a MODELLED chip, and, after the one `[REPLAY {event_date}]` post, `kind: betterstack` with the id Better Stack returned, or `kind: failed` or `kind: dry_run` shown as the honest card. Every other past jam has `kind: replayed_detection`.
3. "Block the track here" returns 61 frames from one GET and the 0-60 min slider plays them on a phone; the rewinder moves along one track over the whole recording since `{first_ts}` and steps through any recorded day, with gaps drawn as gaps; every advent bulb opens its day there.
4. The deck's QR (a fixed image of `https://fairylines.app/`) opens the app on a phone within 3 s over 4G; once the short domain is attached, `/go` answers a 301 to `/` (see `docs/placeholder-checks.md` check 3); the public app has no `/pitch` route.
5. The numbers audit passes: every number the UI can show is recomputed in a test from the lake or flagged modelled.
6. The counters and the LIVE/REPLAY badge show real recorded history from `{first_ts}`.
7. The smoke test (component 7.11: 50 virtual users for 60 s over the warm list) passes with zero unexpected statuses; repeat requests show `CF-Cache-Status: HIT`; `/healthz` answers in under 100 ms on the API's own onrender host before and after the run. The README states "built today vs before", and the repo history shows the day's work.
8. Tapping a jammed stretch selects the jam and does not open the block sheet; the Half sheet shows "Jams here since"; the replay Half sheet has the Time of day track; 1,200 m shows "1.2 km"; a cleared jam is still listed 10 min after CLEARED.

**Quality bar.**
- Every number is recomputed from the lake in a test or carries `modelled=true` (in CORE a jam's evidence is the `observed[]` rows of its file); MODELLED chips on every modelled number; every past jam carries `REPLAYED DETECTION`; a failed or dry-run Better Stack call is shown as such, never hidden. Golden tests on fixtures for the detector step function, the batch pass, Snowdrift, closure, the chunk builder and the Better Stack writer in dry-run; no network calls in tests.
- The phone build stays within the section 6a budget, with sizes printed in CI.
- A one-page `QA.md`: what is measured, what is modelled, anything that failed.

**Must not.**
- Invent data, or show mock or fixture data in the app.
- Write to any transit system, or call Golemio from anything but the single API poller at the section 4 rate.
- Add deck.gl, Motion, a map wrapper, 3D, an LLM-rephrased narration, games or leaderboards, accounts, cookies, a per-visitor ID, SSE or WebSocket to phones, or a third-party URL shortener.
- Edit `contracts/`, change the Render region or the disk, let anything public trigger a Better Stack write, or show a replayed detection as an incident that existed at the time.
- Deploy, sync the Blueprint, change plans or restart the API during the presentations; the Pi's uploads are paused for that window by the recorder flag.

**A natural decomposition** (a suggestion; the coordinator decides): the twelve component specs of `contracts/components.md`. Scaffold, mocks and fixtures (7.1) run first, so frontend work never waits for the engine. Folder owners: `contracts/module-interfaces.md`, Owners table.

| Spec | Component | Folder | Rows |
|---|---|---|---|
| 7.1 | Scaffold, mocks and fixtures | repo root, `fixtures/` | 1, S13 |
| 7.2 | Data and lake | `ingest/` | 2, S7 |
| 7.3 | Segment graph, Snowdrift and closure | `sim/` | 3, 7, 8, S0c, S6, S7 |
| 7.4 | Detector, batch pass and advent doors | `monitor/` | 4, 5, 6, 14, S0a, S0d, S2, S5, S8 |
| 7.5 | Better Stack incident path | `monitor/incidents/` | 9, S3, S4 |
| 7.6 | API | `api/` | 10, 11, 12, S0a, S8 |
| 7.7 | MCP server | `mcp_server/` | S12 |
| 7.8 | Map | `web/src/map/` | 15, S0d, S10 |
| 7.9 | Phone app and desktop panels | `web/src/phone/`, `web/src/panels/` | 8, 16, 17, S0e, S0f, S9, S10 |
| 7.10 | (removed 5 Dec: pitch page; number kept) | - | - |
| 7.11 | Render deployment and smoke test | `render.yaml`, `load/`, `warm.sh` | 19, S13 |
| 7.12 | History rewinder | `web/src/rewind/` (backend in `api/`) | 12, 13, S1 |

---

## 8. Demo

Moved: featured jam and owner pin: `contracts/components.md` 7.4, `contracts/detector.yaml` `featured_rule`, `contracts/pitch.md` section 11 (b); same stop area: 7.4, `contracts/detector.yaml` `area`, `docs/design/DESIGN.md` "On-screen strings that carry these numbers"; lead rule: `contracts/detector.yaml` `lead`, `contracts/placeholders.md` section 6; placeholders: `contracts/placeholders.md` section 2; Better Stack on the day: `contracts/betterstack.md` sections 8.1 and 9, component 7.5; the pitch: `contracts/pitch.md`; after the QR: 6a.

---

## 9. Risks & mitigations (product risks, ranked by what kills the demo)

Moved: the rules found only here are in `contracts/components.md` 7.2 (GTFS format change), 7.4 (night jams read before autopost) and 7.8 (fps fallback), `docs/PRE-DAY.md` "Before 9 Dec" (Cursor Project setup) and `contracts/pitch.md` section 5 (status page); the rest is already in sections 4 and 7 and `contracts/components.md` 7.5, 7.6, 7.8 and 7.11.

---

## 10. Sources

Moved to `docs/SOURCES.md`.
