<!-- tier: CORE -->
# Placeholders, lead outcomes and honesty strings

Tier: CORE. Sections 2, 6 and 7 were moved here word for word from the old `contracts/pitch.md` on 5 Dec 2026 (edits: the deck is no longer an app route); `contracts/pitch.md` is now the deck contract.

Every value in braces is a placeholder. It is filled on the day from a real response, never typed by hand. No event, stop name, date, time, id or count is written in this file.

## 1. Why this file exists

Why this file exists: the one placeholder list for the repo. Section numbers are kept from the old `pitch.md` so references stay valid.

## 2. Placeholders (the one list)

This is the one list for the whole repo. `docs/SPEC.md` points to it. It holds every placeholder of the app. Each is filled at run time from the field named here. Other files use these names with the same meaning.

| Placeholder | Filled from |
|---|---|
| `{demo_event}` | the featured jam (`contracts/components.md` 7.4, "Featured jam"; `contracts/detector.yaml`, `featured_rule`). In the first-screen row "Replay {demo_event}" it is shown as `Replay {from_name} → {to_name} · {event_date}` of `/api/incident/{featured_jam_id}`, never as the raw `jam_id` |
| `{demo_stop}` | the stop the first view is centred on when no jam is open (with one or more open jams the first view frames them), until `{demo_event}` is confirmed at M3; given in the kickoff message after the Monday lake check; format (a stop name as in `/api/topology`): `contracts/README.md` |
| `{featured_jam_id}` | its `jam_id`: `featured_jam_id` in `/api/stats` |
| `{event_date}` | the Prague date of `t_start` in the per-jam file (written form in `contracts/betterstack.md`) |
| `{event_day}` | the same date written `YYYY-MM-DD`, for URL paths |
| `{t_detect}` | `t_detect` in the per-jam file |
| `{detect_latency}` | `t_detect` minus `t_start` in the per-jam file (the jam's two stored times; there is no field of its own). in a sentence "4 min 40 s" (under a minute "40 s", whole minutes "2 min") |
| `{asof}` | `forecasts[].asof` in the per-jam file |
| `{lead_outcome}` | the on-screen string of `official.outcome` in the per-jam file: one of five strings, for outcome A, B, R, C or D (section 6). The app only, for every jam whose `official` is not null (a live jam has `official: null` and no lead line) |
| `{lead_min}` | `official.lead_min` in the per-jam file: signed whole minutes, can be negative (`official.lead_s` holds the signed seconds). The app only |
| `{alert_seen}` | `official.first_seen` in the per-jam file: the open feed's own timestamp of the first version with the alert, shown `HH:MM:SS` Prague time (the app only, section 6) |
| `{alert_start}` | `official.alert_start` in the per-jam file: the alert's own start time, shown `HH:MM` Prague time. It is null when the alert has none (the app only, section 6) |
| `{incident_id}` | `betterstack.incident_id` in the per-jam file |
| `{bs_status}` | `betterstack.status` in the per-jam file |
| `{bs_created_at}` | `betterstack.created_at` in the per-jam file |
| `{code}` | `betterstack.http` in the per-jam file |
| `{bs_title}` | `title` of the create entry of `messages[]` in the per-jam file (the app only) |
| `{bs_error}` | `betterstack.error` in the per-jam file (the app only) |
| `{area_name}` | `area.name` in the per-jam file: a stop name of the featured jam |
| `{area_trams}` | `area.trams_n` in the per-jam file: distinct trams in the featured jam and the jams attached to it |
| `{area_lines}` | `area.lines` in the per-jam file (the app only) |
| `{trams_now}` | the number of rows in `v` of the live file whose `vehicle_id` starts with `service-0-` (trams; prefixes: `contracts/detector.yaml`). The file holds every vehicle; only trams are counted and drawn |
| `{from_name}`, `{to_name}` | `from_name` and `to_name` in the per-jam file: the two stop names of the jam |
| `{n}` | in `OBSERVED · {n} trams stuck`: the number of `vehicles` of the `observed[]` entry for the shown minute (head tram included; replay: the handle's minute, live: the newest entry), e.g. `3` |
| `{n_queued}` | trams queued behind the head: `n_queued` of the LiveJam (live), or of the `observed[]` entry for the handle's minute (replay hero, sketch 6), e.g. `2` |
| `{day}` | in the REPLAY badge: the Prague date written `D Mon`, e.g. `9 Dec` |
| `{N}` | in `LIVE · {N} s ago` and "last update {N} s ago": whole seconds since `ts` of the live file (the last good poll), e.g. `12` |
| `{speed}` | in the rewinder's REPLAY badge only (`t` in the page URL; the feed-down badge `REPLAY · {day} {hh:mm}` has no speed): the playback speed, page URL key `x` (`1`, `10` or `60`; `contracts/conventions.md`, Page URL keys), e.g. `10` |
| `{first_ts}` | `first_ts` of the manifest, also given in `/api/stats`; shown in Prague time |
| `{first_day}` | the Prague date of `{first_ts}`, written D Mon, for example 30 Nov |
| `{jams_total}` | `jams` in `/api/stats`: all jams detected in the recording since `{first_ts}` (owner, attached and minor jams) |
| `{lead_n}` | `lead.n_with_alert` in `/api/stats`: jams with outcome A or B, both a stop match. Outcome R (a line match only) is not counted (the app only) |
| `{median_lead_min}` | `lead.median_min` in `/api/stats`: the median of `lead_min` over those `{lead_n}` jams. Outcome R is not in the median. It can be negative. It is null when `{lead_n}` is 0 (the app only) |
| `{jams_per_day_max}` | `jams_per_day_max` in `/api/stats`: owner jams (creates) on the busiest fully recorded day with floor `major`. Used by the owner's decision on autopost at milestone M3, 13:45: autopost is on for the day if it is 12 or fewer, else off (`contracts/betterstack.md`, section 8.1) |
| `{sample_event}` | the one real recorded jam whose hours the owner copies into `samples/` before the day (`contracts/README.md`). It need not be `{demo_event}` |
| `{custom-domain}` | the short domain of the hosting plan in `docs/PRE-DAY.md`; the app is at `https://{custom-domain}/` |

The per-jam file is the response of `/api/incident/{featured_jam_id}`. `area` is display only: a headline built from the owner jam and the jams attached to it by `part_of`. Nothing is detected, ranked, posted or forecast from it. It is set for every owner jam, so it is never null for the featured jam. For every other jam `area` is null.

Every other brace in this file is a path parameter or a field of the response named beside it (`{day}`, `{hh:mm}`, `{HHMM}`, `{t}`, `{target}`, `{minutes}`, `{jam_id}`). `{day}` in a path is `YYYY-MM-DD`; in the REPLAY badge it is the row of section 2.

## 6. Lead outcome in the app

The lead is not shown or spoken in the deck, and neither is the city-alert clause of the app's card sentence (`docs/design/DESIGN.md`, "Incident card"). The reason: an alert's own start time can lie before our fire time, so a "we were first" claim is not safe on stage. The median lead is never shown in the deck either.

In the app the `{lead_outcome}` line of the incident card (`docs/SPEC.md` section 6f) is there for every jam whose `official` is not null (every replay jam; a live jam has `official: null` and shows no lead line), and the median-lead counter is shown only when `{lead_n}` is 1 or more and always with its base.

Under the `{lead_outcome}` line the card in the app has one info line with both times:

`FEED {alert_seen} · ALERT START {alert_start}`

- It is shown when an alert was matched (outcome A, B or R). For outcomes C and D there is no such line.
- `{alert_seen}` is `official.first_seen`: the open feed's own timestamp of the first version with the alert, shown `HH:MM:SS` Prague time.
- `{alert_start}` is `official.alert_start`: the alert's own start time (`alerts.start` of that first version, epoch seconds), shown `HH:MM` Prague time. The batch pass stores it. When the alert has no start time it is null, and the line shows only the FEED part: `FEED {alert_seen}`.
- The line is information only. It changes no outcome and no number.

`{lead_outcome}` is exactly one of five stored strings.

| Outcome | On screen (`{lead_outcome}`) | When |
|---|---|---|
| A | `OPEN FEED: {lead_min} MIN LATER` | stop match, `{lead_min}` is 1 or more |
| B | `OPEN FEED HAD IT · WE CONFIRM` | stop match, `{lead_min}` under 1 |
| R | `OPEN FEED: RELATED ALERT` | line match only. No minutes are shown |
| C | `OPEN FEED: NO ALERT AT ALL` | no alert matched in the window |
| D | `OPEN FEED: NOT MEASURABLE` | a recorder gap or the start of recording falls inside the window |

**Lead claim, one rule.** Compare the detector's fire time `{t_detect}` with the open feed's own timestamp of the first version with the alert, for an official alert matched to the jam on a stop, and take off 60 s as a margin. That timestamp is `alerts.snapshot_ts` of the first alerts feed version that holds the alert: the feed's header time. The recorder polls the feed every 60 s. `lead_s` = the open feed's own timestamp of the first version with the alert - `{t_detect}` - 60 s. The field names `first_seen` and `alert_first_seen` keep their names. `official.lead_min` is `lead_s` / 60 in whole minutes, rounded toward zero: 119 s gives 1 and -119 s gives -1. It is signed: a negative value means the open feed was first. The search window runs from 15 min before the stall to 60 min after it clears. The batch pass decides the outcome.

**Matching.** Inside the search window an alert is matched to a jam in one of two ways:

- **Stop match:** the alert's text (`alerts.header`) holds a stop name of the jam (`from_name` or `to_name`), compared without case and without diacritics, or `alerts.stop_ids` holds a stop of the jam. The feed's alerts carried no stop ids (0 of 645 stored rows, MEASURED 3 Dec 2026).
- **Line match:** the alert names a line of the jam (`alerts.route_ids`) and no stop of it.

The alert taken is the stop-matched alert with the earliest feed timestamp of its first version. If there is none, it is the line-matched alert with the earliest one. `official.match` stores which it was: `"stop"`, `"line"` or null (no alert matched).

A lead is counted only on a stop match. The reason: a general notice that lists many lines can match any jam on those lines, so a line match earns no lead. For outcome R `official.lead_s` and `official.lead_min` are null, and `alert_id`, `first_seen` and `alert_start` are set: the alert is real, only its link to this jam is weak. `{lead_n}` counts jams with outcome A or B only. Outcome R is not in the count and not in the median.

The wording is always "open feed". The number comes from the public feed as our recorder stored it and says nothing about what the operator knew.

## 7. Honesty strings (exact)

- `REPLAYED DETECTION`
- "Our detector would have fired at {t_detect}. No Better Stack incident existed then."
- `MODELLED · forecast as computed at {asof}`
- "No recording {hh:mm}-{hh:mm} (recorder offline)"
- "Recording starts {first_ts}. Nothing earlier exists."
- The created stamp `{bs_created_at}` is the day of the pitch, not the day of the event, and is shown in the app only.
- `[REPLAY {event_date}]` is the title prefix of the one replay incident in Better Stack, with metadata `Mode: replay`.
- `MODELLED` sits on every modelled number and beside the forecast line.
- The stamp `LIVE · {N} s ago` (phone, sketches 1-4; the desktop clock badge `LIVE {hh:mm:ss}`, `docs/SPEC.md` 6c) or a REPLAY badge is on screen whenever vehicles are: `REPLAY · {day} {hh:mm} · {speed}×` in the rewinder (`t` in the page URL), or `REPLAY · {day} {hh:mm}` with "last update {N} s ago" when the feed is down and there is no `t` (`contracts/openapi.yaml`, LiveFile.mode).
- The card never shows an id that Better Stack did not return. Never a fake id.
