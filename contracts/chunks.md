<!-- Tier: CORE. Hourly keyframes are STRETCH (S1) and marked below. -->

# Chunk format

Tier: **CORE** (5-minute chunks). **STRETCH (S1)**: hourly keyframes.
This file is the single source for the chunk format. The old spec section 4 table that held it is gone from `docs/SPEC.md`.
Read with: `contracts/openapi.yaml` (routes, time-zone rules), `contracts/cache-headers.md` and section 7.6 of `contracts/components.md` (who builds chunks).
Every value in the example is a placeholder: example, not real data.

## Tiers of the rewinder

| Part | Tier | Reads |
|---|---|---|
| Day picker (one bulb per recorded day; tapping a bulb opens that day) and ONE track over the whole recording, in 5-min bins with jam marks and gaps | CORE | `GET /api/history/index` (`contracts/schemas/history.json`) |
| One-day track in 5-min steps; each step loads one 5-min chunk | CORE | `/chunks/v1/{day}/{HHMM}.json.gz` (this file) |
| Play and pause at 1x, 10x, 60x | CORE | the same 5-min chunks |
| Hourly keyframes, 600x, smooth drag preview | STRETCH (S1) | `/chunks/v1/{day}/h{HH}.json.gz` |

The rewinder works on every recorded day since `{first_ts}`, with gaps drawn as gaps.

Prefetch while playing: at 1x and 10x the client loads 1 chunk ahead of the one it plays. At 60x it loads 2 chunks ahead, because at 60x one 5-minute chunk lasts 5 s of wall time.

## What a chunk is

- Path: `/chunks/v1/{day}/{HHMM}.json.gz`. `{day}` is the Prague local date `YYYY-MM-DD`. `{HHMM}` is a 5-minute mark of Prague local wall time.
- One chunk covers 5 minutes: one step per 10 s snapshot, so 30 steps.
- Positions only. No bearing, no delay and no jam state. Replay draws trams as dots, so no heading is needed. A chunk holds trams only (`vehicle_id` starts with `service-0-`). The live file still carries every vehicle; the screens count and draw trams only (`{trams_now}`, about 300 to 400). The live file is not changed by this: it keeps its bearing. Jam state comes from `GET /api/anomalies/{day}` and `GET /api/incident/{jam_id}`. Lone-tram flags are live only: no chunk holds one and the replay draws none.
- One row per changed position: the vehicle table once, the full state at the start, then in each later step one row for every vehicle whose position changed in that step. A vehicle that reports from the same spot gets no row. Sizes: section "Measured size" below.
- Rows are bucketed by `snapshot_ts` converted to Prague local time, never by the lake partition names.
- `v1` in the path is the format version. A past day's chunk is written once from `lake/positions` and never rebuilt.
- Sent with `Content-Encoding: gzip` and `Content-Type: application/json`. The browser unpacks it.

## Shape

```json
{
  "v": 1,
  "day": "{YYYY-MM-DD}",
  "start": "{local ISO time of the first step, with offset}",
  "step_s": 10,
  "veh": [["{vehicle_id}", "{route_id}", "{trip_id}"]],
  "f0": [[0, 0]],
  "d": [
    [[0, 0, 0]],
    []
  ]
}
```

| Field | Meaning |
|---|---|
| `v` | Format version, `1`. |
| `day` | Prague local date. |
| `start` | Time of step 0, Prague local, ISO 8601 with offset. |
| `step_s` | Seconds between steps. `10` in a 5-minute chunk. |
| `veh` | The vehicle table, once per file. Row = `[vehicle_id, route_id, trip_id]`. A row's position in this list is its `idx`. |
| `f0` | The full state at step 0, in `veh` order. Row = `[lat_e5, lon_e5]`. |
| `d` | One array per later step (steps 1 to 29). Each holds one row for every vehicle whose position changed in that step. Row = `[idx, dlat, dlon]`, or `[idx, null]` when the vehicle leaves. An empty array means nothing moved in that step. |

## Integer scaling

- `lat_e5` and `lon_e5` are latitude and longitude times 100,000, rounded to an integer (5 decimals, as in the live file).
- `dlat` and `dlon` are integer differences from that vehicle's previous value, in the same unit.
- A chunk row has no bearing (owner's decision, 4 Dec 2026).

## The 600 s retention rule

A vehicle stays in the chunk while its last fix is at most 600 s old. The builder decides this from the lake rows, so a fix from an unchanged position counts: a tram that stands for an hour and keeps reporting stays on the map the whole time. After that it gets one row `[idx, null]` and is gone.
Why 600 s: a standing tram was silent for up to 495 s (MEASURED 2 Dec 2026, one day, trams only). A shorter limit would drop standing trams from the map.
`f0` carries forward the last known position of every vehicle whose last fix is at most 600 s old at step 0.

## How a reader rebuilds a frame

1. Fetch the chunk whose 5-minute window holds time `t`.
2. Start from `f0`: for each `idx`, position = `f0[idx]`.
3. Apply `d[0]`, then `d[1]`, and so on, up to the step that holds `t`. For a row `[idx, dlat, dlon]`: add `dlat` and `dlon` to the vehicle's position. For a row `[idx, null]`: remove the vehicle.
4. A vehicle with no row in a step keeps its last position. The reader carries each vehicle's last position forward inside a recorded stretch.
5. Never carry a position across a recording gap. The gaps of the day come from `gaps[]` in `GET /api/anomalies/{day}`; the gaps of the whole recording are in `GET /api/history/index`. Inside a gap the map shows no vehicles and the gap is hatched. A vehicle seen before a gap is not drawn as standing through it.
6. Divide by 100,000 to get degrees.
7. NO_SIGNAL is not drawn in replay: a chunk has no row for a vehicle that reports from the same spot, so silence and standing look the same.
8. A chunk carries no vehicle state. STANDING is live only: replay does not draw it, and every vehicle that is not in a jam is drawn as MOVING (owner's rule of 3 Dec 2026, see "Measured size"). STALLED comes from `observed[].vehicles` of the opened jam (`GET /api/incident/{jam_id}`; in the URL path `>` is sent as `%3E` and `@` as `%40`).
9. A chunk carries no bearing. Replay draws each tram as a dot. A replay part that needs a direction derives it from the vehicle's movement, or is live only.

Step `k` is at time `start + k x step_s`. Step 0 is `f0`; step `k` (k from 1) is `f0` plus `d[0]` to `d[k-1]`.

## Measured size

MEASURED 3 Dec 2026 on the recorder Pi with a throwaway script (outside the repo). It built every chunk of the first 83 recorded hours in memory, all vehicles, in the trial format with one row per fresh fix (a row also when the position did not change), `gzip -9`. The trial format carried a bearing in every row. The format of this file now has none, so the figures of this first table are for the older, larger format. A chunk now holds trams only: its measured size is the trams-only row of "Does another shape make the chunk smaller?" below; build time and total size re-measured on the day (UNMEASURED).

| What | Value |
|---|---|
| Chunks built | 991 |
| Rows in `d`, all chunks | 17.25 M (12 % of them with deltas 0) |
| All chunks together | 148.5 MB gz; about 41.7 MB gz per full day |
| Busiest chunk (most rows) | 3,168 vehicles, 34,155 rows, 798 KB of JSON, 283.7 KB gz |
| Median chunk | 158 KB gz; 95 % are under 253 KB gz |
| Chunks over 150 KB gz | 544 of 991 |

**Build time.** The script built all 991 chunks in about 11.5 minutes on the Pi: one thread, in memory, `gzip -9`, with the Parquet read included (MEASURED 3 Dec 2026, one run). Render is a different machine, so its time is UNMEASURED.

**Why 3,168 vehicles and about 11 rows per vehicle.** The spec gives a tram fix about every 52 s, and the fleet on the map at one moment is far smaller than 3,168. The chunk figures are larger for these reasons (MEASURED 3 Dec 2026, one hour file of Wed 2 Dec per check):

- The vehicle table of a chunk is not a count at one moment. It lists every id seen in the 5 minutes, plus every id heard in the 10 minutes before (the 600 s carry-over). So 3,168 is a count over about 15 minutes, at the morning peak.
- 52 s is a tram figure. Trams sent about 1.43 M of the 17.25 M rows, about 8 %. The other 92 % come from buses, trains and the other modes, which report more often.
- Repeats are not the cause: the lake keeps one row per vehicle and fix time, so every row is a fresh fix.
- Duplicate ids are not the cause: in those 5 minutes 1 trip was carried by two ids, and 6 fixes had the same time and place under two ids.
- "About 1,300", the figure the spec once typed, is too low for a weekday. Vehicles with a fresh fix inside one minute: 2,678 at the peak (06:57) and 1,784 at midday (12:57). This is no longer an open point: the spec types no vehicle count. On screen it is the computed `{trams_now}` (rows in `v` of the live file whose `vehicle_id` starts with `service-0-`). Live file size: about 2,700 vehicles at the weekday peak and about 1,800 at midday.

The busiest 5 minutes by mode (rebuilt from two hour files; this rebuild had 3,131 ids):

| Mode | Ids in the vehicle table | Rows in the 5 min | Rows per id | Median time between fixes |
|---|---|---|---|---|
| Bus | 2,357 | 25,674 | 11.0 | 19 s |
| Metro | 83 | 2,296 | 28.0 | 10 s |
| Train | 239 | 2,152 | 12.1 | 16 s |
| Tram | 399 | 1,921 | 5.0 | 47 s |
| Trolleybus | 52 | 314 | 6.0 | 42 s |
| All | 3,131 | 32,363 | 10.7 | |

So buses are 79 % of the rows. Every id had a trip id.

**Does another shape make the chunk smaller?** The same chunk, built in other shapes:

| Shape | gz size |
|---|---|
| One row per fresh fix (trial format) | 269.6 KB |
| Changed positions only, with bearing (the format until 4 Dec 2026) | 255.8 KB |
| Changed positions, no bearing, all vehicles | 207.4 KB |
| Buses only | 202.3 KB |
| Trams only (what a chunk now holds) | 19.5 KB |

Nothing cheap brings an all-vehicle chunk under 150 KB gz. Leaving out the bearing saves 19 %. Only leaving out the buses makes it small. The owner dropped the bearing (4 Dec 2026), and a chunk now holds trams only. So the busiest 5 minutes are about 19.5 KB gz, against 207 KB gz with all vehicles (MEASURED 3 Dec 2026, one chunk).

Totals for the whole recording in this format: build time and total size re-measured on the day (UNMEASURED).

Not explained: the full run counted 34,155 rows and 283.7 KB gz for this chunk, and the rebuild from two hour files 31,057 rows and 269.6 KB gz in the same trial format.

The owner's rule: over 150 KB gz, STANDING is live only. So a chunk holds changed positions only, and replay draws no STANDING.

What that saves is small. On the busiest recorded hour the largest chunk was 269.4 KB gz with the deltas-0 rows and 255.6 KB gz without them, about 5 % less (MEASURED 3 Dec 2026, one hour, both with bearing). Without the bearing an all-vehicle rush-hour chunk is about 207 KB gz; trams only, the busiest 5 minutes are about 19.5 KB gz. How a phone copes with one such chunk per 5-minute step is UNMEASURED (the list of such targets: `contracts/components.md`, "Phone performance budget").

## NOT IN SPEC, proposed (needs the owner's OK)

No decision covers these three cases. The smallest rule is proposed for each.

| Case | Proposed rule |
|---|---|
| A vehicle first appears after step 0 | It is in `veh`, and its `f0` entry is `null`. Its first row in `d` carries absolute values: `[idx, lat_e5, lon_e5]`. |
| A vehicle leaves and comes back in the same chunk | After `[idx, null]`, its next row carries absolute values, as above. |
| A snapshot is missing (recorder or feed gap) | The step's array is empty. The reader learns of the gap from `gaps[]`, not from the chunk. In the first step after a gap, the builder writes `[idx, null]` for every vehicle that was on the map before the gap. A vehicle seen in that step or later then gets a row with absolute values, as in the first case, so nothing is bridged. If the gap covers step 0, `f0` holds `null` for every vehicle. |

## Hourly keyframes (STRETCH, S1)

- Path: `/chunks/v1/{day}/h{HH}.json.gz`. `{HH}` is the hour of Prague local wall time.
- The same shape with `step_s` 60: one step per minute, 60 steps per file.
- Used only for the 600x speed and the smooth drag preview. The CORE rewinder never reads them. It reads the history index and the 5-minute chunks only.

## Who writes a chunk

| Chunk | Written by | Rebuilt |
|---|---|---|
| A past day | `lake/positions`, by step 1 of `POST /admin/build` | Never. Not even under `redo` (STRETCH, S0a). |
| Today, closed | The live poller | Once, when the Pi's hour arrives. This fills the holes left by deploys. |
| Today, open (the current 5 minutes) | The live poller, on every poll | On every poll. |

## Cache headers

By reference: see the `/chunks/v1/...` rows of `contracts/cache-headers.md`. Only a past day's chunk is `immutable`. Today's chunks are not. A missing chunk is 404 `no-store`.
