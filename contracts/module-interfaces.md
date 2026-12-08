<!-- Tier: CORE -->

# contracts/module-interfaces.md : in-process contracts (Python 3.12). Frozen at M0. Owners write the code; callers use only these signatures.

## Owners
| Thing | Owner | Path |
|---|---|---|
| `api/main.py` (FastAPI app object `app`, `/healthz`, router mounting) | 7.1 scaffold writes it at M0 (healthz answers from memory only, never waits on the graph build, the poller or the pool). After M0 7.6 owns it and the routers `api/routes_*.py`. | `api/main.py` |
| Live poller (Golemio fetch, decode, latest delays) | 7.6 | `api/poller.py` |
| Event bus | 7.4 (producer side owner; 7.6 only reads it) | `monitor/bus.py` |
| `step`, live loop, batch pass, history index, `feed_health`, `derived/stats.json`, `derived/detector_state.json` | 7.4 | `monitor/` |
| Better Stack writer + admin helpers, `derived/featured.json` (written only by `replay_post`; 7.4 and the API only read it) | 7.5 | `monitor/incidents/` |
| Lake reader, GTFS timetable, segment graph, edge matcher, Snowdrift, presets, compute pool | 7.2 + 7.3 | `ingest/`, `sim/` |
| Mocks, fixtures, repo tools, the dependency files (`requirements.txt`, `requirements-dev.txt`, `web/package.json` and its lockfile), `web/vite.config.ts`, `web/tsconfig.json`, `web/src/config.ts` (`export const DEMO_STOP = "…"`: the kickoff's `{demo_stop}`, a stop name exactly as in `/api/topology` `stops[].name`, e.g. `"Karlovo náměstí"`), and `web/src/map/stub.ts` until 7.8 replaces it | 7.1 (other components ask the coordinator for changes) | `mocks/`, `fixtures/`, `tools/` |
| Deploy and load files | 7.11 | `render.yaml`, `load/`, `warm.sh` |

## Types (all in `monitor/types.py`, owner 7.4)
```python
Row = dict   # one lake/positions row, columns of contracts/schemas/lake.json, e.g.
             # {"snapshot_ts": 1796820300, "vehicle_id": "service-0-9315", "trip_id": "22_1043_261201", "route_id": "L22",
             #  "start_date": "20261209", "lat": 50.07571, "lon": 14.41887, "bearing": 112.0, "speed": None,
             #  "current_stop_sequence": 14, "vehicle_ts": 1796820292, "dt": "2026-12-09"}
             # snapshot_ts / vehicle_ts: int epoch seconds UTC. Only trams (vehicle_id starts "service-0-") go to step().
Event = dict # {"seq": 41, "ts": "2026-12-09T13:41:20+01:00", "type": "jam"|"incident"|"tool_call", "data": {...}}
             # ts = ISO Prague of the snapshot_ts; data.snapshot_ts = same moment as int. "incident" = a writer result (create/resolve/suppressed).
             # The admin replay post (replay_post, 7.5) publishes "incident" envelopes only (writer results, the create and the resolve of section 9 of contracts/betterstack.md) and never a "jam" event.
             # A jam transition is {"type":"jam","data":{"type":"watch"|"incident"|"growing"|"clearing"|"cleared", "jam_id":..., "jam_key":..., "level":..., "n_queued":..., "lines":["22"], "signals":["E1","E2"], "reopened": False, "snapshot_ts":...}}
             # data.type is exactly detector.yaml `implementation.event_types` (watch is STRETCH, S0d). A reopen is not a type: it is an "incident" with "reopened": True (detector.yaml test vector V09).
class StepContext(NamedTuple):
    snapshot_ts: int          # 1796820300
    feed_ok: bool             # True when feed_health() holds
    gap_before: bool          # True when a manifest gap ends just before this snapshot: reset all stall clocks
    matcher: "EdgeMatcher"    # sim.matching.EdgeMatcher
    stop_times: "StopTimes"   # sim.timetable.StopTimes
    delays: dict              # {"22_1043_261201": 90}: trip_id -> latest delay in s, from api.poller.latest_delays() (live); {} in the batch pass. Read only by guard G1.
```

## Calls
```python
# monitor/detector.py (7.4): pure, used by live and batch
def step(state: dict, snapshot_rows: list[Row], ctx: StepContext) -> tuple[dict, list[Event]]: ...

# monitor/live.py (7.4): the poller (api/poller.py, 7.6) calls ONLY this, once per poll, after decoding. Never blocks > 1 s (step is pure and fast).
# on_poll keeps the tram rows (vehicle_id starts "service-0-") of the decoded poll as one list[Row] and passes that same list to feed_health() and to step().
def on_poll(rows: list[Row], snapshot_ts: int, http_ok: bool, feed_header_ts: int, delays: dict[str, int]) -> None: ...
# snapshot_ts = the poll's fetch time, epoch s floored (e.g. 1796820300); feed_header_ts = the GTFS-RT header time (e.g. 1796820295); delays = api.poller.latest_delays(), e.g. {"22_1043_261201": 90}.
# A failed poll is passed as on_poll([], fetch_ts, False, last_feed_header_ts, delays): feed_health fails and detector.yaml feed_health.live_gap_rule applies.
# After step() on_poll hands the writer its tick (monitor.incidents.writer.on_tick below) without waiting.
def current_live_body() -> dict: ...                    # the LiveIncidents body (incident.json) of GET /api/incidents/live
def feed_ok() -> bool: ...                              # read by /healthz, /api/stats
def start() -> None: ...                                # called once by api/main.py startup (7.6) before the poller task starts, and the poller task starts only after `sim.today_graph()` has returned (so the first `on_poll` always finds the matcher; `/healthz` and the static-file routes answer meanwhile): loads derived/detector_state.json, records the boot time (startup grace of contracts/betterstack.md section 8), calls monitor.incidents.writer.start(); returns in < 1 s

# monitor/health.py (7.4)
def feed_health(http_ok: bool, snapshot_ts: int, feed_header_ts: int, now_ts: int, rows: list[Row]) -> dict: ...
# rows: the SAME list[Row] (the Row type above, no other type) that on_poll then passes to step() for this snapshot.
# -> {"feed_ok": False, "failed": ["min_trams"], "trams_n": 42, "tram_fresh_pct": 82.5}
# feed_ok: every check of detector.yaml `feed_health` holds. failed names the checks that do not hold ([] when feed_ok).
# trams_n = number of rows; tram_fresh_pct = % of those rows whose vehicle_ts is within fresh_window_s of snapshot_ts.
# This is the one definition; the thresholds are detector.yaml `feed_health`.

# monitor/bus.py (7.4)
def publish(event_type: str, data: dict, snapshot_ts: int) -> Event: ...  # appends one Event to the ring and returns it, e.g. publish("jam", {...}, 1796820300) -> {"seq": 41, ...}
def read_since(seq: int) -> list[Event]: ...            # ring of the last 500, used by GET /events (STRETCH, S9)

# monitor/batch.py (7.4): POST /admin/build step 2
def run_batch(days: list[str]) -> dict: ...             # {"days": 10, "jams": 212, "owners": 9}  (days = Prague "YYYY-MM-DD")
# The caller (7.6, POST /admin/build) passes every Prague day from the manifest first_ts to yesterday, e.g. ["2026-11-30", ..., "2026-12-08"]; run_batch skips a day whose derived/jams/_done/{day} marker holds the running detector_version.
# The batch pass never runs over today's Prague date: today's jams come from the live detector. It still writes a today entry {"day": today, "partial": false, "door": null} as the last item of history days[] (owner, 7 Dec).
# Today's /api/anomalies/{today} is built by the API (7.6) from the per-jam files with mode live whose t_start has today's Prague date, in the order of contracts/severity.md.
# Each row of that list: edge = jam_key; n_queued = the highest n_queued over observed[]; lines = the union of observed[].lines; severity = severity.level; severity_score = severity.score; area_name = area.name when area is not null, else area.name of the file derived/jams/{part_of}.json when part_of is set, else from_name; every other AnomalyJam key is the per-jam key of the same name; door = the first jam of that list with part_of null and level at or above the floor, else null. Example: a file whose observed[] holds n_queued 1, 3, 2 gives n_queued 3.

# monitor/incidents/writer.py (7.5)
def start() -> None: ...                                # starts the one writer task (queue + worker thread), runs the orphan sweep (detector.yaml state_persistence.orphan_sweep); called by monitor.live.start()
def on_tick(events: list[Event], jams: dict, snapshot_ts: int, feed_ok: bool) -> None: ...  # put_nowait on the writer queue, never blocks; jams = a copy of state["jams"] after step(), each record at least {"jam_key", "level", "part_of", "owner": True, "t_clear", "cleared_ts": 1796820300 | None}; the writer reads part_of and the owner mark only from here (components.md 7.5). owner = True from the tick the jam becomes an owner by contracts/detector.yaml part_of.rule (2) (part_of null and level at or above the floor), and it stays True for the life of the jam, also after CLEARED and on a reopen (part_of.owner_restart); else False; cleared_ts = the snapshot_ts of the jam's latest CLEARED event (part_of.window and part_of.resolve count from it), None while the jam is not CLEARED, so a reopen sets it back to None; a CLEARED jam stays in jams for 900 s (detector.yaml state_persistence.cleared_retention); feed_ok = ctx.feed_ok of this tick, e.g. True

# monitor/incidents/admin.py (7.5): the admin routes of 7.6 call these
def replay_post(jam_id: str) -> tuple[int, dict]: ...   # (status, body) exactly as openapi /admin/incident/{jam_id}
def pause() -> dict: ...                                # POST /admin/betterstack/pause: {"paused": True, "breaker_tripped": False}
def resume() -> dict: ...                               # POST /admin/betterstack/resume, also resets the breaker: {"paused": False, "breaker_tripped": False}
def stats_block() -> dict: ...                          # exactly openapi Stats.betterstack: {"autopost": False, "dry_run": True, "paused": False, "open_n": 0, "breaker_tripped": False}

# api/poller.py (7.6)
def latest_delays() -> dict[str, int]: ...              # {"22_1043_261201": 90}  trip_id -> seconds, for sim and for forecasts

# ingest/lake.py (7.2)
def iter_day(day: "datetime.date") -> Iterator[dict]: ...  # one Snapshot per distinct snapshot_ts, ascending: {"snapshot_ts": 1796820300, "gap_before": False, "rows": [Row, ...]}; day = Prague calendar day, reads dt D-1 and D, keeps rows whose Prague date is `day`
def gaps_for_day(day: "datetime.date") -> list[dict]: ...  # [{"from": "2026-12-09T12:03:10+01:00", "to": "2026-12-09T12:04:30+01:00", "seconds": 80}]  (Prague +01:00, see conventions.md; `seconds` is internal: a served Gap carries only from/to, incident.json Gap)
def read_manifest() -> dict: ...                        # raw, as the recorder wrote it
def gtfs_zip_for(day: "datetime.date") -> "Path": ...  # the timetable rule of components.md 7.2: the newest DATA_DIR/gtfs/PID_GTFS_YYYY-MM-DD.zip dated <= day whose feed_end_date >= day, e.g. Path("/var/data/gtfs/PID_GTFS_2026-12-09.zip"); used by the batch pass and today_stop_times()
def stats() -> dict: ...                                # the manifest part of openapi Stats only: {"snapshots": 79600, "positions": 0, "stop_updates": 0, "trips": 0, "days": 10, "first_ts": "2026-11-29T23:00:04+00:00", "last_ts": "2026-12-09T12:41:20+00:00"} (first_ts / last_ts copied from the manifest string unchanged)
# The stats route (7.6) assembles Stats: this dict + derived/stats.json (lead, jams_per_day, jams_per_day_max; jams = lead.n_jams) + featured_jam_id (derived/featured.json, else row 0 of derived/demo_candidates.json, else null) + betterstack = monitor.incidents.admin.stats_block() + feed_ok = monitor.live.feed_ok() + detector_version + its own build. Before the first batch pass: lead = {"median_min": null, "n_with_alert": 0, "n_jams": 0}, jams = 0.

# sim/timetable.py (7.2)
class StopTimes:
    def trip_stops(self, trip_id: str) -> list[tuple[int, str, int, int]]: ...  # [(stop_sequence, stop_id, arr_s, dep_s)], seconds after service-date midnight, Prague
    def first_departure_s(self, trip_id: str) -> int | None: ...  # 48600 = 13:30:00 after service-date midnight; x-invented: None when the trip is not in the day's GTFS
    def in_gtfs(self, trip_id: str) -> bool: ...                 # True when trip_id runs on the service date, e.g. "22_1043_261201"
def load_stop_times(gtfs_zip: "Path", service_date: "datetime.date") -> StopTimes: ...  # the day's tram trips from the timetable rule of components.md 7.2, e.g. (Path("gtfs/PID_GTFS_2026-12-09.zip"), date(2026, 12, 9))
def today_stop_times() -> StopTimes: ...  # StopTimes of today's Prague service date, built once per date with today_graph() and kept in memory; the live matcher, the live forecast and closure() use it; e.g. on 9 Dec it equals load_stop_times(gtfs_zip_for(date(2026, 12, 9)), date(2026, 12, 9))

# sim/graph.py (7.3)
def build_segment_graph(gtfs_zip: "Path", service_date: "datetime.date") -> dict: ...   # SegmentGraph dict of derived.json; returns a dict, writes nothing
def write_segment_graph(graph: dict, path: "Path | None" = None) -> "Path": ...  # default path DATA_DIR/derived/segment_graph.json (components.md, Segment graph), returned
def today_graph() -> dict: ...                                                     # the SegmentGraph of today's Prague service date, built once per service date and kept in memory; rebuilt at the date rollover (openapi.yaml, closure route)

# sim/matching.py (7.3): the rule is detector.yaml `position_matching`
class EdgeMatcher:
    def __init__(self, graph: dict, stop_times: "StopTimes"): ...  # one matcher per service date, e.g. EdgeMatcher(today_graph(), load_stop_times(zip, date(2026, 12, 9)))
    def match(self, row: Row) -> "tuple[str, float] | None": ...   # ("U163Z2P>U237Z1P", 412.5) = edge id, metres from the edge's first platform; None = unmatched

# sim/engine.py (7.3)
# trips = the StopTimes object of that service date (load_stop_times(gtfs_zip_for(day), day), or today_stop_times() live); sim/engine reads the trips from it. e.g. jam_forecast("U163Z2P>U237Z1P", 1796820300, today_graph(), today_stop_times(), latest_delays())
def snowdrift(graph: dict, trips: object, delays: dict[str, int], blocked_edges: list[str], t0: int, block_min: int | None) -> list[dict]: ...  # frames {"m": 10, "held": 7, "edges": {"U163Z2P>U237Z1P": 3}, "lines": ["18","22"], "queue_m": 245, "modelled": True}; edges is a dict here; `closure()` converts it to pairs, `jam_forecast()` to `sorted(edges)`
def closure(t: str, target: str, minutes: int, delays: dict[str, int] | None = None) -> dict: ...    # ClosureResponse of openapi
def closure_gz(t: str, target: str, minutes: int, delays: dict[str, int] | None = None) -> bytes: ...  # the same ClosureResponse, gzipped, the bytes the LRU stores and the route sends
def jam_forecast(jam_key: str, t_detect: int, graph: dict, trips: object, delays: dict[str, int] | None) -> list[dict]: ...  # 4 ForecastFrame dicts (plus_min 0,10,20,30), edges as plain ids
def resolve_presets(graph: dict) -> list[dict]: ...    # Preset list of derived.json
ENGINE_VERSION: int = 1                                # part of the closure cache key (openapi, closure route)

# sim/pool.py (7.3): ONE pool for the process, created by api/main.py startup and re-created by the same code (7.6) at the date rollover (openapi.yaml, closure route); 2 worker processes forked after the graph is loaded
POOL: "ComputePool"
class ComputePool:
    def submit_visitor(self, fn, *args) -> "Future | None": ...   # None when no slot is free -> the route answers 503 {"error": "busy", "detail": "Two closures are computing; try again in a few seconds."}
    def submit_background(self, fn, *args) -> "Future": ...       # returns a Future at once and never blocks the caller; the job waits in a queue for a slot and uses at most 1 of the 2
```
## Forecast write rule
At the tick a jam fires (INCIDENT), `monitor/live.py` writes `derived/jams/{jam_id}.json` at once with `forecasts: []`, calls `POOL.submit_background(sim.jam_forecast, ...)`, and when the Future resolves (target under 5 s) rewrites the file once, atomically, with `forecasts: [{"asof": <t_detect ISO>, "delay_source": "live", "frames": [...]}]`, the `Forecast` of `incident.json` (`asof` = the moment the forecast is made as of, e.g. `2026-12-09T13:45:00+01:00`; `delay_source` = `live` when the poller's delays were used, `timetable` when `delays={}`). Only monitor/ writes per-jam files, and only through `monitor/jamfile.py` `update_jam_file(jam_id: str, patch: dict) -> None` (7.4): under one process-wide lock it reads the file, replaces the top-level keys named in `patch`, and writes it atomically (temp file, then `os.replace`), e.g. `update_jam_file("U163Z2P>U237Z1P@20261209T124500Z", {"forecasts": [...]})`. Key owners: `monitor/live.py` writes every key except `forecasts`, `messages`, `kind` and `betterstack`, at most once per poll and only when one of them changed (`observed[]` gains one entry per Prague minute); the forecast callback writes `forecasts`, and `replay_post` (7.5) writes it too, once, when it makes another jam the featured one and that file holds `forecasts: []` (it calls `sim.jam_forecast(..., delays={})` as the batch pass does); the Better Stack writer and `replay_post` (7.5) write `messages`, `kind` and `betterstack`. The batch pass runs in the build's own process: it calls `sim.jam_forecast(...)` directly (no POOL) for the featured past jam with `delays={}`, and writes only files of past days that have no `mode: live` and no entry in `derived/incidents.json`. sim/ and api/ never write a per-jam file.

## State files (all under DATA_DIR/derived/)
`stats.json` = `{"lead": {...}, "jams_per_day": [...], "jams_per_day_max": 9, "stale_days": []}` (`stale_days` is an array of day strings as openapi Stats, always `[]` in CORE) (written by the batch pass, read by the stats route); `featured.json` = `{"jam_id": "U163Z2P>U237Z1P@20261209T124500Z"}` (owner 7.5: written only by `replay_post`; 7.4 and the API only read it; survives restarts; absent = featured is the computed default); `detector_state.json` (the whole `step()` state; rules in `contracts/detector.yaml` `state_persistence`).
