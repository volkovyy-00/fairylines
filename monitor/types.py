"""Types from contracts/module-interfaces.md (copied; owner 7.4 after foundation)."""

from __future__ import annotations

from typing import NamedTuple

Row = dict  # one lake/positions row, columns of contracts/schemas/lake.json, e.g.
# {"snapshot_ts": 1796820300, "vehicle_id": "service-0-9315", "trip_id": "22_1043_261201", "route_id": "L22",
#  "start_date": "20261209", "lat": 50.07571, "lon": 14.41887, "bearing": 112.0, "speed": None,
#  "current_stop_sequence": 14, "vehicle_ts": 1796820292, "dt": "2026-12-09"}
# snapshot_ts / vehicle_ts: int epoch seconds UTC. Only trams (vehicle_id starts "service-0-") go to step().
Event = dict  # {"seq": 41, "ts": "2026-12-09T13:41:20+01:00", "type": "jam"|"incident"|"tool_call", "data": {...}}
# ts = ISO Prague of the snapshot_ts; data.snapshot_ts = same moment as int. "incident" = a writer result (create/resolve/suppressed).
# The admin replay post (replay_post, 7.5) publishes "incident" envelopes only (writer results, the create and the resolve of section 9 of contracts/betterstack.md) and never a "jam" event.
# A jam transition is {"type":"jam","data":{"type":"watch"|"incident"|"growing"|"clearing"|"cleared", "jam_id":..., "jam_key":..., "level":..., "n_queued":..., "lines":["22"], "signals":["E1","E2"], "reopened": False, "snapshot_ts":...}}
# data.type is exactly detector.yaml `implementation.event_types` (watch is STRETCH, S0d). A reopen is not a type: it is an "incident" with "reopened": True (detector.yaml test vector V09).


class StepContext(NamedTuple):
    snapshot_ts: int  # 1796820300
    feed_ok: bool  # True when feed_health() holds
    gap_before: bool  # True when a manifest gap ends just before this snapshot: reset all stall clocks
    matcher: "EdgeMatcher"  # sim.matching.EdgeMatcher
    stop_times: "StopTimes"  # sim.timetable.StopTimes
    delays: dict  # {"22_1043_261201": 90}: trip_id -> latest delay in s, from api.poller.latest_delays() (live); {} in the batch pass. Read only by guard G1.
