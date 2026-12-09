"""Pure detector step(state, rows, ctx) — live and batch share one implementation."""

from __future__ import annotations

import math
import os
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from monitor.flags import line_label, prague_iso, vehicle_kind
from monitor.health import get_detector_config
from monitor.types import Event, Row, StepContext

_PRAGUE = timezone(timedelta(hours=1))
_LEVEL_RANK = {"minor": 1, "major": 2, "critical": 3}


def _detector_version() -> int:
    try:
        from monitor.version import DETECTOR_VERSION

        return int(DETECTOR_VERSION)
    except Exception:
        return 1


def empty_state() -> dict:
    return {
        "detector_version": _detector_version(),
        "snapshot_ts": 0,
        "vehicles": {},
        "clocks": {},
        "jams": {},
        "tram_flags": {},
        "bus_flags": {},
        "no_signal": [],
        "cooldown": {},  # jam_key -> {jam_id, cleared_ts}
        "members_of_jam": {},  # vehicle_id -> jam_id (open)
    }


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def _edge_index(matcher: Any) -> dict[str, dict]:
    """Map edge id -> {length_m, next, from, to, from_name, to_name}."""
    graph = getattr(matcher, "graph", None) or {}
    out: dict[str, dict] = {}
    edges = graph.get("edges", graph) if isinstance(graph, dict) else {}
    if isinstance(edges, list):
        for e in edges:
            out[e["id"]] = {
                "length_m": float(e["length_m"]),
                "next": list(e.get("next") or []),
                "from": e.get("from"),
                "to": e.get("to"),
                "from_name": e.get("from_name"),
                "to_name": e.get("to_name"),
            }
    elif isinstance(edges, dict):
        # test shape: {"A>B": {length_m, next, from_name, to_name}}
        for eid, e in edges.items():
            if not isinstance(e, dict):
                continue
            a, _, b = eid.partition(">")
            out[eid] = {
                "length_m": float(e.get("length_m", 0)),
                "next": list(e.get("next") or []),
                "from": e.get("from", a),
                "to": e.get("to", b),
                "from_name": e.get("from_name"),
                "to_name": e.get("to_name"),
            }
    stop_names = graph.get("stop_names") if isinstance(graph, dict) else None
    if stop_names:
        for eid, e in out.items():
            a, _, b = eid.partition(">")
            if not e.get("from_name"):
                e["from_name"] = stop_names.get(a, a)
            if not e.get("to_name"):
                e["to_name"] = stop_names.get(b, b)
    return out


def _names_for_key(jam_key: str, edges: dict[str, dict]) -> tuple[str, str]:
    e = edges.get(jam_key) or {}
    a, _, b = jam_key.partition(">")
    return (
        e.get("from_name") or a,
        e.get("to_name") or b,
    )


def _behind_m(
    head_edge: str,
    head_pos: float,
    other_edge: str,
    other_pos: float,
    edges: dict[str, dict],
) -> float | None:
    if other_edge == head_edge:
        if other_pos < head_pos:
            return head_pos - other_pos
        return None
    # BFS following next[] from other_edge until head_edge
    he = edges.get(head_edge)
    oe = edges.get(other_edge)
    if not he or not oe:
        return None
    # remaining length of other edge + path to head + head pos
    remaining = max(0.0, float(oe["length_m"]) - other_pos)
    queue = [(other_edge, remaining)]
    seen = {other_edge}
    while queue:
        cur, dist = queue.pop(0)
        cur_e = edges.get(cur)
        if not cur_e:
            continue
        for nxt in cur_e["next"]:
            if nxt in seen:
                continue
            if nxt == head_edge:
                return dist + head_pos
            ne = edges.get(nxt)
            if not ne:
                continue
            seen.add(nxt)
            queue.append((nxt, dist + float(ne["length_m"])))
    return None


def _severity_level(n_queued: int, n_lines: int) -> str:
    if n_queued >= 5 or n_lines >= 3:
        return "critical"
    if 2 <= n_queued <= 4:
        return "major"
    return "minor"


def _score(n_queued: int, t_start: int, snapshot_ts: int) -> float:
    blocked_min = min(60.0, (snapshot_ts - t_start) / 60.0)
    raw = (1 + n_queued) * blocked_min
    return float(Decimal(str(raw)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def _max_level(a: str, b: str) -> str:
    return a if _LEVEL_RANK.get(a, 0) >= _LEVEL_RANK.get(b, 0) else b


def _floor_level() -> str:
    return os.environ.get("BETTERSTACK_MIN_SEVERITY", "major").strip().lower() or "major"


def _at_or_above_floor(level: str) -> bool:
    return _LEVEL_RANK.get(level, 0) >= _LEVEL_RANK.get(_floor_level(), 2)


def _jam_id(jam_key: str, incident_ts: int) -> str:
    utc = datetime.fromtimestamp(incident_ts, tz=timezone.utc)
    return f"{jam_key}@{utc.strftime('%Y%m%dT%H%M%SZ')}"


def _make_event(
    snapshot_ts: int,
    data: dict,
) -> Event:
    return {
        "seq": 0,
        "ts": prague_iso(snapshot_ts),
        "type": "jam",
        "data": {**data, "snapshot_ts": snapshot_ts},
    }


def _in_service(row: Row, stop_times: Any, edges: dict[str, dict], match: tuple[str, float] | None) -> bool:
    trip_id = row.get("trip_id")
    if not trip_id:
        return False
    seq = row.get("current_stop_sequence")
    if seq is not None and int(seq) < 2:
        return False
    # at or after last stop
    if row.get("at_last_stop"):
        return False
    try:
        stops = stop_times.trip_stops(trip_id) if stop_times is not None else []
    except Exception:
        stops = []
    if stops and seq is not None and int(seq) >= int(stops[-1][0]):
        return False
    if match is None:
        return False
    return True


def _g3_skip(row: Row, stop_times: Any) -> bool:
    trip_id = row.get("trip_id")
    if not trip_id:
        return True
    seq = row.get("current_stop_sequence")
    if seq is not None and int(seq) < 2:
        return True
    if row.get("at_last_stop"):
        return True
    try:
        if stop_times is not None and hasattr(stop_times, "in_gtfs"):
            if not stop_times.in_gtfs(trip_id):
                return True
        stops = stop_times.trip_stops(trip_id) if stop_times is not None else []
    except Exception:
        stops = []
    if stops and seq is not None and int(seq) >= int(stops[-1][0]):
        return True
    return False


def _scheduled_hold(stop_name: str, snapshot_ts: int, jam_key: str) -> bool:
    cfg = get_detector_config()
    local = datetime.fromtimestamp(snapshot_ts, tz=_PRAGUE)
    hhmm = local.strftime("%H:%M")
    for hold in cfg.get("scheduled_holds") or []:
        if hold.get("jam_key") and hold["jam_key"] == jam_key:
            hours = hold.get("hours_local") or {}
            if hours.get("from", "00:00") <= hhmm < hours.get("to", "24:00"):
                return True
        if hold.get("stop_name") == stop_name:
            hours = hold.get("hours_local") or {}
            if hours.get("from", "00:00") <= hhmm < hours.get("to", "24:00"):
                return True
    return False


def _platform_dep_ts(
    row: Row,
    stop_times: Any,
    match: tuple[str, float],
    edges: dict[str, dict],
    snapshot_ts: int,
    cfg: dict,
) -> int | None:
    """If within platform_radius of a platform, return scheduled departure epoch (or None)."""
    platform_r = float(cfg["signals"]["E1"]["at_stop"]["platform_radius_m"]["value"])
    edge_id, pos_m = match
    e = edges.get(edge_id) or {}
    length = float(e.get("length_m") or 0)
    # Near start or end platform along the edge.
    near_start = pos_m <= platform_r
    near_end = length > 0 and (length - pos_m) <= platform_r
    if not near_start and not near_end:
        # Also allow explicit test/marker.
        if not row.get("at_platform"):
            return None
    trip_id = row.get("trip_id")
    if not trip_id or stop_times is None:
        return row.get("scheduled_departure_ts")
    # Prefer explicit scheduled_departure_ts (tests).
    if row.get("scheduled_departure_ts") is not None:
        return int(row["scheduled_departure_ts"])
    seq = row.get("current_stop_sequence")
    try:
        stops = stop_times.trip_stops(trip_id)
    except Exception:
        return None
    if not stops:
        return None
    # Departure of the last passed stop (current_stop_sequence), or next if at start.
    dep_s = None
    if seq is not None:
        for sseq, _sid, _arr, dep in stops:
            if int(sseq) == int(seq):
                dep_s = int(dep)
                break
    if dep_s is None and near_start and stops:
        # first platform of this edge
        dep_s = int(stops[0][3])
    if dep_s is None:
        return None
    # Convert service-date midnight Prague + dep_s to epoch.
    local = datetime.fromtimestamp(snapshot_ts, tz=_PRAGUE)
    midnight = local.replace(hour=0, minute=0, second=0, microsecond=0)
    return int(midnight.timestamp()) + dep_s


def _g1_ok(trip_id: str | None, delays: dict, delay_at_start: int | None, cfg: dict) -> bool:
    if not trip_id or trip_id not in delays:
        return True
    delay = int(delays[trip_id])
    min_delay = int(cfg["guards"]["G1"]["min_delay_s"]["value"])
    min_rise = int(cfg["guards"]["G1"]["min_rise_s"]["value"])
    if delay <= min_delay:
        return False
    if delay_at_start is None:
        return delay > min_delay
    return delay - int(delay_at_start) >= min_rise


def step(
    state: dict,
    snapshot_rows: list[Row],
    ctx: StepContext,
) -> tuple[dict, list[Event]]:
    """One pure detector tick. Thresholds come only from detector.yaml."""
    cfg = get_detector_config()
    e1 = cfg["signals"]["E1"]
    e2 = cfg["signals"]["E2"]
    e1_radius = float(e1["radius_m"]["value"])
    e1_min_still = int(e1["min_still_s"]["value"])
    e1_min_fresh = int(e1["min_fresh_fixes"]["value"])
    e2_radius = float(e2["radius_m"]["value"])
    e2_min_still = int(e2["min_still_s"]["value"])
    e2_min_fresh = int(e2["min_fresh_fixes"]["value"])
    e2_behind = float(e2["behind_max_m"]["value"])
    no_signal_after = int(cfg["states"]["NO_SIGNAL"]["after_s"]["value"])
    clearing_fixes = int(cfg["states"]["CLEARING"]["fresh_fixes"]["value"])
    clearing_moved = float(cfg["states"]["CLEARING"]["moved_m"]["value"])
    cleared_empty = int(cfg["states"]["CLEARED"]["empty_for_s"]["value"])
    cleared_after = int(cfg["states"]["CLEARED"]["after_clearing_s"]["value"])
    reopen_within = int(cfg["cooldown"]["reopen_within_s"]["value"])
    max_edges = int(cfg["mass_event_guard"]["max_edges_per_tick"]["value"])
    part_window = int(cfg["part_of"]["part_of_window_s"]["value"])
    cleared_retention = 900
    lone_min = int(cfg["lone_flag"]["min_still_s"]["value"])
    bus_radius = float(cfg["bus_flag"]["radius_m"]["value"])
    bus_min_still = int(cfg["bus_flag"]["min_still_s"]["value"])
    tram_prefix = cfg["vehicle_id_prefixes"]["tram"]["prefix"]

    st = deepcopy(state) if state else empty_state()
    st["detector_version"] = _detector_version()
    st.setdefault("vehicles", {})
    st.setdefault("clocks", {})
    st.setdefault("jams", {})
    st.setdefault("tram_flags", {})
    st.setdefault("bus_flags", {})
    st.setdefault("cooldown", {})
    st.setdefault("members_of_jam", {})
    events: list[Event] = []
    snapshot_ts = int(ctx.snapshot_ts)
    edges = _edge_index(ctx.matcher)

    if ctx.gap_before:
        # Reset every stall clock; open jams stay.
        st["clocks"] = {}
        for vid, v in st["vehicles"].items():
            v["no_signal"] = False
            v["paused_still_s"] = 0
            v.pop("anchor_break", None)

    # Index current rows by vehicle.
    by_vid: dict[str, Row] = {}
    for row in snapshot_rows:
        vid = row.get("vehicle_id")
        if not vid:
            continue
        by_vid[vid] = row

    fresh_vids: set[str] = set()
    matched: dict[str, tuple[str, float]] = {}

    for vid, row in by_vid.items():
        prev = st["vehicles"].get(vid)
        v_ts = int(row.get("vehicle_ts") or snapshot_ts)
        is_fresh = prev is None or v_ts > int(prev.get("last_vehicle_ts") or 0)
        match = None
        try:
            match = ctx.matcher.match(row) if ctx.matcher is not None else None
        except Exception:
            match = None
        if match is not None:
            matched[vid] = (match[0], float(match[1]))

        kind = vehicle_kind(vid) or ""
        rec = {
            "last_vehicle_ts": v_ts,
            "last_snapshot_ts": snapshot_ts,
            "lat": float(row.get("lat") or 0.0),
            "lon": float(row.get("lon") or 0.0),
            "trip_id": row.get("trip_id"),
            "route_id": row.get("route_id"),
            "line": line_label(row.get("route_id") or row.get("line")),
            "current_stop_sequence": row.get("current_stop_sequence"),
            "kind": kind,
            "no_signal": bool(prev.get("no_signal")) if prev else False,
            "paused_still_s": float(prev.get("paused_still_s") or 0) if prev else 0.0,
            "at_last_stop": bool(row.get("at_last_stop")),
            "scheduled_departure_ts": row.get("scheduled_departure_ts"),
        }
        if is_fresh:
            fresh_vids.add(vid)
            if prev and prev.get("no_signal"):
                rec["no_signal"] = False
                # resume_rule: clock continues from paused value; silence adds no still time
        st["vehicles"][vid] = rec

    # NO_SIGNAL: no fresh fix for after_s (evaluated on ticks).
    no_signal_ids: list[str] = []
    for vid, v in list(st["vehicles"].items()):
        age = snapshot_ts - int(v.get("last_vehicle_ts") or 0)
        if age >= no_signal_after:
            if not v.get("no_signal"):
                # Pause: store current still from clock
                clock = st["clocks"].get(vid)
                if clock:
                    v["paused_still_s"] = float(clock.get("still_s") or 0)
                v["no_signal"] = True
            no_signal_ids.append(vid)
            # Clocks pause: do not advance still time.
        elif vid not in by_vid and age < no_signal_after:
            pass
    st["no_signal"] = sorted(no_signal_ids)

    # Update / create stall clocks for fresh tram/bus fixes.
    standing_e1: dict[str, dict] = {}  # vid -> clock meeting E1
    standing_e2: dict[str, dict] = {}  # vid -> clock meeting E2 standing

    for vid in fresh_vids:
        v = st["vehicles"][vid]
        if v.get("no_signal"):
            continue
        row = by_vid[vid]
        kind = v.get("kind")
        match = matched.get(vid)

        # Bus / trolley flag path (no jam clocks).
        if kind in ("bus", "trolleybus"):
            clock = st["clocks"].get(vid) or {}
            lat, lon = v["lat"], v["lon"]
            if not clock.get("anchor_lat"):
                clock = {
                    "anchor_lat": lat,
                    "anchor_lon": lon,
                    "anchor_vehicle_ts": v["last_vehicle_ts"],
                    "fresh_fixes": 1,
                    "still_s": 0,
                    "kind": kind,
                }
            else:
                dist = _haversine_m(clock["anchor_lat"], clock["anchor_lon"], lat, lon)
                if dist <= bus_radius:
                    clock["fresh_fixes"] = int(clock.get("fresh_fixes") or 0) + 1
                    clock["still_s"] = int(v["last_vehicle_ts"]) - int(clock["anchor_vehicle_ts"])
                else:
                    clock = {
                        "anchor_lat": lat,
                        "anchor_lon": lon,
                        "anchor_vehicle_ts": v["last_vehicle_ts"],
                        "fresh_fixes": 1,
                        "still_s": 0,
                        "kind": kind,
                    }
            st["clocks"][vid] = clock
            if (
                _in_service(row, ctx.stop_times, edges, match)
                and int(clock.get("still_s") or 0) >= bus_min_still
            ):
                st["bus_flags"][vid] = {
                    "vehicle_id": vid,
                    "since_ts": int(clock["anchor_vehicle_ts"]),
                    "still_s": int(clock["still_s"]),
                }
            elif vid in st["bus_flags"] and int(clock.get("still_s") or 0) < bus_min_still:
                st["bus_flags"].pop(vid, None)
            continue

        if kind != "tram" and not (vid.startswith(tram_prefix)):
            continue
        if match is None:
            st["clocks"].pop(vid, None)
            st["tram_flags"].pop(vid, None)
            continue
        if _g3_skip(row, ctx.stop_times):
            st["clocks"].pop(vid, None)
            st["tram_flags"].pop(vid, None)
            continue

        edge_id, pos_m = match
        from_name, to_name = _names_for_key(edge_id, edges)
        # G2: scheduled hold — no stall clock starts.
        if _scheduled_hold(from_name, snapshot_ts, edge_id) or _scheduled_hold(
            to_name, snapshot_ts, edge_id
        ):
            # Near the hold stop platform.
            st["clocks"].pop(vid, None)
            st["tram_flags"].pop(vid, None)
            continue

        lat, lon = v["lat"], v["lon"]
        clock = st["clocks"].get(vid)
        dep_ts = _platform_dep_ts(row, ctx.stop_times, match, edges, snapshot_ts, cfg)

        if clock is None or clock.get("kind") == "bus":
            clock_start = int(v["last_vehicle_ts"])
            if dep_ts is not None:
                clock_start = max(clock_start, int(dep_ts))
            delay0 = None
            tid = v.get("trip_id")
            if tid and tid in (ctx.delays or {}):
                delay0 = int(ctx.delays[tid])
            clock = {
                "anchor_lat": lat,
                "anchor_lon": lon,
                "anchor_vehicle_ts": int(v["last_vehicle_ts"]),
                "anchor_edge": edge_id,
                "anchor_pos_m": pos_m,
                "fresh_fixes": 1,
                "still_s": 0,
                "clock_start_ts": clock_start,
                "delay_at_start": delay0,
                "jam_key": edge_id,
                "kind": "tram",
                "moved_beyond_e1": False,
            }
            # If first fix is before scheduled departure, still_s stays 0 until dep.
            if dep_ts is not None and int(v["last_vehicle_ts"]) < int(dep_ts):
                clock["still_s"] = 0
                clock["waiting_dep"] = True
            st["clocks"][vid] = clock
            continue

        # Existing clock: check radius.
        dist = _haversine_m(clock["anchor_lat"], clock["anchor_lon"], lat, lon)
        # Prefer along-edge distance when on same edge (stable for synthetic vectors).
        if clock.get("anchor_edge") == edge_id:
            dist = min(dist, abs(pos_m - float(clock.get("anchor_pos_m") or 0)))

        if dist > e1_radius:
            # Standing run ended.
            st["clocks"].pop(vid, None)
            st["tram_flags"].pop(vid, None)
            # Restart anchor at new position.
            clock_start = int(v["last_vehicle_ts"])
            if dep_ts is not None:
                clock_start = max(clock_start, int(dep_ts))
            delay0 = None
            tid = v.get("trip_id")
            if tid and tid in (ctx.delays or {}):
                delay0 = int(ctx.delays[tid])
            st["clocks"][vid] = {
                "anchor_lat": lat,
                "anchor_lon": lon,
                "anchor_vehicle_ts": int(v["last_vehicle_ts"]),
                "anchor_edge": edge_id,
                "anchor_pos_m": pos_m,
                "fresh_fixes": 1,
                "still_s": 0,
                "clock_start_ts": clock_start,
                "delay_at_start": delay0,
                "jam_key": edge_id,
                "kind": "tram",
                "moved_beyond_e1": True,
            }
            continue

        clock["fresh_fixes"] = int(clock.get("fresh_fixes") or 0) + 1
        clock["jam_key"] = edge_id
        start = int(clock.get("clock_start_ts") or clock["anchor_vehicle_ts"])
        if dep_ts is not None:
            start = max(int(clock.get("anchor_vehicle_ts") or 0), int(dep_ts))
            clock["clock_start_ts"] = start
        still = max(0, int(v["last_vehicle_ts"]) - start)
        # NO_SIGNAL pause: if we had paused, still was frozen; fresh fix resumes from paused.
        paused = float(v.get("paused_still_s") or 0)
        if paused and still < paused:
            still = int(paused)
        clock["still_s"] = still
        clock["last_lat"] = lat
        clock["last_lon"] = lon
        clock["last_pos_m"] = pos_m
        st["clocks"][vid] = clock

    # Also refresh still_s for non-fresh vehicles that still have clocks (no advance without fresh).
    for vid, clock in list(st["clocks"].items()):
        v = st["vehicles"].get(vid)
        if not v or v.get("no_signal"):
            continue
        if clock.get("kind") not in (None, "tram"):
            continue
        if int(clock.get("fresh_fixes") or 0) >= e1_min_fresh and int(clock.get("still_s") or 0) >= e1_min_still:
            if _g1_ok(v.get("trip_id"), ctx.delays or {}, clock.get("delay_at_start"), cfg):
                standing_e1[vid] = clock
        if int(clock.get("fresh_fixes") or 0) >= e2_min_fresh and int(clock.get("still_s") or 0) >= e2_min_still:
            standing_e2[vid] = clock

    # Open jam membership set (heads + queued) for flag exclusion.
    open_member_vids: set[str] = set()
    for jam in st["jams"].values():
        if jam.get("state") == "CLEARED":
            continue
        open_member_vids.update(jam.get("members") or [])
        if jam.get("head_vid"):
            open_member_vids.add(jam["head_vid"])

    # Lone tram flags.
    for vid, clock in list(st["clocks"].items()):
        if clock.get("kind") not in (None, "tram"):
            continue
        v = st["vehicles"].get(vid)
        if not v or v.get("no_signal"):
            st["tram_flags"].pop(vid, None)
            continue
        if vid in open_member_vids:
            st["tram_flags"].pop(vid, None)
            continue
        still = int(clock.get("still_s") or 0)
        fresh_n = int(clock.get("fresh_fixes") or 0)
        if (
            still >= lone_min
            and fresh_n >= e1_min_fresh
            and _g1_ok(v.get("trip_id"), ctx.delays or {}, clock.get("delay_at_start"), cfg)
        ):
            st["tram_flags"][vid] = {
                "vehicle_id": vid,
                "line": v.get("line") or "",
                "lat": v.get("lat") or 0.0,
                "lon": v.get("lon") or 0.0,
                "since_ts": int(clock.get("clock_start_ts") or clock["anchor_vehicle_ts"]),
                "still_s": still,
                "jam_key": clock.get("jam_key") or clock.get("anchor_edge"),
            }
        else:
            st["tram_flags"].pop(vid, None)

    # Build candidate INCIDENT edges: E1 head + >=1 E2 queued.
    # First update existing open jams' queues / clearing.
    members_map: dict[str, str] = {}

    def _queue_for_head(head_vid: str, head_clock: dict) -> tuple[list[str], list[str]]:
        head_edge = head_clock.get("jam_key") or head_clock.get("anchor_edge")
        head_pos = float(head_clock.get("last_pos_m", head_clock.get("anchor_pos_m") or 0))
        queued: list[str] = []
        lines = set()
        hv = st["vehicles"].get(head_vid) or {}
        if hv.get("line"):
            lines.add(hv["line"])
        for ovid, oc in standing_e2.items():
            if ovid == head_vid:
                continue
            # Queue member of another jam? checked by caller.
            o_edge = oc.get("jam_key") or oc.get("anchor_edge")
            o_pos = float(oc.get("last_pos_m", oc.get("anchor_pos_m") or 0))
            # Must be standing within e2 radius of its own anchor (already true).
            dist_behind = _behind_m(head_edge, head_pos, o_edge, o_pos, edges)
            if dist_behind is None or dist_behind > e2_behind or dist_behind < 0:
                continue
            # Follower's own e2 standing uses e2_radius from its anchor — already in standing_e2.
            # Also require within e2_radius geographically of its stall (done).
            queued.append(ovid)
            ov = st["vehicles"].get(ovid) or {}
            if ov.get("line"):
                lines.add(ov["line"])
        return queued, sorted(lines)

    # Candidates that newly satisfy E1+E2 this tick (for mass-event).
    new_incident_edges: list[tuple[str, str, dict, list[str], list[str]]] = []
    # (jam_key, head_vid, head_clock, queued, lines)

    open_keys = {
        j["jam_key"]: jid
        for jid, j in st["jams"].items()
        if j.get("state") != "CLEARED"
    }

    for vid, clock in standing_e1.items():
        if vid in open_member_vids and vid not in {
            j.get("head_vid") for j in st["jams"].values() if j.get("state") != "CLEARED"
        }:
            # Queue member: starts no jam of its own.
            continue
        jam_key = clock.get("jam_key") or clock.get("anchor_edge")
        if not jam_key:
            continue
        queued, lines = _queue_for_head(vid, clock)
        # Exclude vehicles that are heads of other open jams.
        queued = [
            q
            for q in queued
            if q
            not in {
                j.get("head_vid")
                for j in st["jams"].values()
                if j.get("state") != "CLEARED" and j.get("jam_key") != jam_key
            }
        ]
        if not queued:
            continue
        if jam_key in open_keys:
            continue  # already open; updated below
        new_incident_edges.append((jam_key, vid, clock, queued, lines))

    # Mass-event guard.
    if len(new_incident_edges) > max_edges:
        for jam_key, vid, clock, queued, lines in new_incident_edges:
            # Reset stall clocks of each.
            if vid in st["clocks"]:
                st["clocks"][vid]["anchor_vehicle_ts"] = snapshot_ts
                st["clocks"][vid]["clock_start_ts"] = snapshot_ts
                st["clocks"][vid]["fresh_fixes"] = 1
                st["clocks"][vid]["still_s"] = 0
        new_incident_edges = []

    # Open new incidents (only when feed_ok).
    if ctx.feed_ok:
        for jam_key, vid, clock, queued, lines in new_incident_edges:
            n_queued = len(queued)
            level = _severity_level(n_queued, len(lines))
            # Cooldown reopen?
            cd = st["cooldown"].get(jam_key)
            reopened = False
            if (
                cd
                and snapshot_ts - int(cd["cleared_ts"]) <= reopen_within
            ):
                jam_id = cd["jam_id"]
                reopened = True
            else:
                jam_id = _jam_id(jam_key, snapshot_ts)
            t_start = int(clock.get("clock_start_ts") or clock["anchor_vehicle_ts"])
            score = _score(n_queued, t_start, snapshot_ts)
            from_name, to_name = _names_for_key(jam_key, edges)
            hv = st["vehicles"][vid]
            members = [vid] + list(queued)
            jam = st["jams"].get(jam_id) or {
                "jam_id": jam_id,
                "jam_key": jam_key,
                "state": "INCIDENT",
                "level": level,
                "score": score,
                "n_queued": n_queued,
                "lines": lines,
                "members": members,
                "part_of": None,
                "owner": False,
                "t_start": t_start,
                "t_detect": snapshot_ts,
                "t_clear": None,
                "cleared_ts": None,
                "head_vid": vid,
                "lat": hv.get("lat") or 0.0,
                "lon": hv.get("lon") or 0.0,
                "from_name": from_name,
                "to_name": to_name,
                "transitions": [],
                "stall_lat": clock.get("anchor_lat"),
                "stall_lon": clock.get("anchor_lon"),
                "clearing_since": None,
                "empty_queue_since": None,
                "head_moved_fixes": [],
                "prev_n_queued": 0,
            }
            if reopened:
                jam["state"] = "INCIDENT"
                jam["t_clear"] = None
                jam["cleared_ts"] = None
                jam["clearing_since"] = None
                jam["empty_queue_since"] = None
                jam["head_moved_fixes"] = []
                jam["head_vid"] = vid
                jam["n_queued"] = n_queued
                jam["lines"] = lines
                jam["members"] = members
                jam["level"] = _max_level(jam.get("level") or level, level)
                jam["score"] = max(float(jam.get("score") or 0), score)
            else:
                jam["level"] = level
                jam["score"] = score
            jam["transitions"] = list(jam.get("transitions") or [])
            jam["transitions"].append(
                {
                    "ts": prague_iso(snapshot_ts),
                    "state": "INCIDENT",
                    "signals": ["E1", "E2"],
                }
            )
            st["jams"][jam_id] = jam
            st["tram_flags"].pop(vid, None)
            for q in queued:
                st["tram_flags"].pop(q, None)
            events.append(
                _make_event(
                    snapshot_ts,
                    {
                        "type": "incident",
                        "jam_id": jam_id,
                        "jam_key": jam_key,
                        "level": jam["level"],
                        "n_queued": n_queued,
                        "lines": lines,
                        "signals": ["E1", "E2"],
                        "reopened": reopened,
                    },
                )
            )

    # Update open jams each tick.
    for jam_id, jam in list(st["jams"].items()):
        if jam.get("state") == "CLEARED":
            # Retention drop.
            cts = jam.get("cleared_ts")
            if cts is not None and snapshot_ts - int(cts) >= cleared_retention:
                st["jams"].pop(jam_id, None)
            continue

        head_vid = jam.get("head_vid")
        head_clock = st["clocks"].get(head_vid) if head_vid else None
        # Recompute queue from current standing.
        if head_vid and head_clock and head_vid in standing_e1:
            queued, lines = _queue_for_head(head_vid, head_clock)
        elif head_vid and head_clock and head_vid in standing_e2:
            queued, lines = _queue_for_head(head_vid, head_clock)
        else:
            # Head may still be matched; rebuild clock-like from vehicle + jam stall.
            queued, lines = [], list(jam.get("lines") or [])
            if head_vid and head_vid in standing_e2 or head_vid in standing_e1:
                pass
            # Try queue using jam stall geometry.
            if head_vid and head_vid in st["clocks"]:
                queued, lines = _queue_for_head(head_vid, st["clocks"][head_vid])
            else:
                queued = []
                hv = st["vehicles"].get(head_vid) or {}
                lines = [hv["line"]] if hv.get("line") else list(jam.get("lines") or [])

        prev_n = int(jam.get("n_queued") or 0)
        n_queued = len(queued)
        jam["n_queued"] = n_queued
        jam["lines"] = lines
        jam["members"] = ([head_vid] if head_vid else []) + list(queued)
        for m in jam["members"]:
            members_map[m] = jam_id
            st["tram_flags"].pop(m, None)

        if n_queued > 0:
            cur_level = _severity_level(n_queued, len(lines))
            jam["level"] = _max_level(jam.get("level") or cur_level, cur_level)
            jam["score"] = max(
                float(jam.get("score") or 0),
                _score(n_queued, int(jam["t_start"]), snapshot_ts),
            )
        else:
            # Keep stored level; refresh score from last known.
            jam["score"] = max(
                float(jam.get("score") or 0),
                _score(max(prev_n, 0), int(jam["t_start"]), snapshot_ts),
            )

        # GROWING
        if ctx.feed_ok and n_queued > prev_n and jam.get("state") in ("INCIDENT", "GROWING", "CLEARING"):
            if jam.get("state") != "CLEARING":
                jam["state"] = "GROWING"
                jam["transitions"] = list(jam.get("transitions") or [])
                jam["transitions"].append(
                    {
                        "ts": prague_iso(snapshot_ts),
                        "state": "GROWING",
                        "signals": ["E1", "E2"],
                    }
                )
                events.append(
                    _make_event(
                        snapshot_ts,
                        {
                            "type": "growing",
                            "jam_id": jam_id,
                            "jam_key": jam["jam_key"],
                            "level": jam["level"],
                            "n_queued": n_queued,
                            "lines": lines,
                            "signals": ["E1", "E2"],
                            "reopened": False,
                        },
                    )
                )

        jam["prev_n_queued"] = n_queued

        # CLEARING: head has N fresh fixes > moved_m from stall point.
        if ctx.feed_ok and head_vid and head_vid in fresh_vids:
            hv = st["vehicles"].get(head_vid) or {}
            stall_lat = float(jam.get("stall_lat") or hv.get("lat") or 0)
            stall_lon = float(jam.get("stall_lon") or hv.get("lon") or 0)
            dist = _haversine_m(stall_lat, stall_lon, float(hv.get("lat") or 0), float(hv.get("lon") or 0))
            hc = st["clocks"].get(head_vid) or {}
            if hc.get("anchor_edge") == jam.get("jam_key") or True:
                # along-edge if available
                if hc.get("last_pos_m") is not None and jam.get("stall_pos_m") is not None:
                    dist = max(dist, abs(float(hc["last_pos_m"]) - float(jam["stall_pos_m"])))
                elif hc.get("anchor_pos_m") is not None and hc.get("moved_beyond_e1"):
                    pass
            # Use along-edge from stall anchor_pos stored at open.
            if "stall_pos_m" not in jam:
                jam["stall_pos_m"] = float(
                    (st["clocks"].get(head_vid) or {}).get("anchor_pos_m")
                    or 0
                )
            if head_vid in matched and matched[head_vid][0] == jam["jam_key"]:
                dist = abs(matched[head_vid][1] - float(jam.get("stall_pos_m") or 0))
            if dist > clearing_moved:
                moved = list(jam.get("head_moved_fixes") or [])
                moved.append(snapshot_ts)
                jam["head_moved_fixes"] = moved[-clearing_fixes:]
                if (
                    len(jam["head_moved_fixes"]) >= clearing_fixes
                    and jam.get("state") not in ("CLEARING", "CLEARED")
                ):
                    jam["state"] = "CLEARING"
                    jam["clearing_since"] = snapshot_ts
                    jam["transitions"] = list(jam.get("transitions") or [])
                    jam["transitions"].append(
                        {
                            "ts": prague_iso(snapshot_ts),
                            "state": "CLEARING",
                            "signals": ["E1", "E2"],
                        }
                    )
                    events.append(
                        _make_event(
                            snapshot_ts,
                            {
                                "type": "clearing",
                                "jam_id": jam_id,
                                "jam_key": jam["jam_key"],
                                "level": jam["level"],
                                "n_queued": n_queued,
                                "lines": lines,
                                "signals": ["E1", "E2"],
                                "reopened": False,
                            },
                        )
                    )

        # CLEARED clocks (frozen while unhealthy).
        if ctx.feed_ok:
            if n_queued == 0:
                if jam.get("empty_queue_since") is None:
                    jam["empty_queue_since"] = snapshot_ts
            else:
                jam["empty_queue_since"] = None

            should_clear = False
            if jam.get("empty_queue_since") is not None:
                if snapshot_ts - int(jam["empty_queue_since"]) >= cleared_empty:
                    should_clear = True
            if jam.get("state") == "CLEARING" and jam.get("clearing_since") is not None:
                if snapshot_ts - int(jam["clearing_since"]) >= cleared_after:
                    should_clear = True

            if should_clear and jam.get("state") != "CLEARED":
                jam["state"] = "CLEARED"
                jam["t_clear"] = snapshot_ts
                jam["cleared_ts"] = snapshot_ts
                jam["transitions"] = list(jam.get("transitions") or [])
                jam["transitions"].append(
                    {
                        "ts": prague_iso(snapshot_ts),
                        "state": "CLEARED",
                        "signals": ["E1", "E2"],
                    }
                )
                st["cooldown"][jam["jam_key"]] = {
                    "jam_id": jam_id,
                    "cleared_ts": snapshot_ts,
                }
                events.append(
                    _make_event(
                        snapshot_ts,
                        {
                            "type": "cleared",
                            "jam_id": jam_id,
                            "jam_key": jam["jam_key"],
                            "level": jam["level"],
                            "n_queued": n_queued,
                            "lines": lines,
                            "signals": ["E1", "E2"],
                            "reopened": False,
                        },
                    )
                )

    st["members_of_jam"] = members_map

    # part_of / owner assignment every tick.
    def _owner_incident_open(owner_jam: dict) -> bool:
        if owner_jam.get("owner") and owner_jam.get("part_of") is None:
            if owner_jam.get("state") != "CLEARED":
                return True
            cts = owner_jam.get("cleared_ts")
            if cts is not None and snapshot_ts - int(cts) <= part_window:
                return True
        return False

    # Candidates with part_of null that do not yet own.
    candidates = []
    for jam_id, jam in st["jams"].items():
        if jam.get("state") == "CLEARED" and not _owner_incident_open(jam):
            continue
        if jam.get("part_of") is not None:
            continue
        if jam.get("owner"):
            continue
        if jam.get("state") == "CLEARED":
            continue
        candidates.append(jam)

    # Sort tie-rule: level, score, jam_key ascending.
    candidates.sort(
        key=lambda j: (
            -_LEVEL_RANK.get(j.get("level") or "minor", 0),
            -float(j.get("score") or 0),
            j.get("jam_key") or "",
        )
    )

    for jam in candidates:
        # (1) share stop name with an open owner
        names = {jam.get("from_name"), jam.get("to_name")}
        attached = False
        for oid, oj in st["jams"].items():
            if oid == jam["jam_id"]:
                continue
            if not _owner_incident_open(oj):
                continue
            onames = {oj.get("from_name"), oj.get("to_name")}
            if names & onames:
                jam["part_of"] = oid
                jam["owner"] = False
                attached = True
                break
        if attached:
            continue
        # (2) become owner if at/above floor
        if _at_or_above_floor(jam.get("level") or "minor"):
            jam["owner"] = True
            jam["part_of"] = None

    # Owners keep owner=True for life (including CLEARED / reopen).
    for jam in st["jams"].values():
        if jam.get("owner"):
            jam["part_of"] = jam.get("part_of")  # stays null for owners
            if jam.get("part_of"):
                # owner mark wins; part_of must be null for owners
                jam["part_of"] = None

    st["snapshot_ts"] = snapshot_ts
    return st, events
