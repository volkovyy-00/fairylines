"""Snowdrift engine and closure helpers (contracts/components.md 7.3)."""

from __future__ import annotations

import gzip
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ENGINE_VERSION: int = 1

_PRAGUE = ZoneInfo("Europe/Prague")
_CONTRACTS = Path(__file__).resolve().parents[1] / "contracts"
_CAPACITY_PATH = _CONTRACTS / "capacity.yaml"
_PRESETS_PATH = _CONTRACTS / "presets.json"

_BLOCK_MINUTES = frozenset({10, 20, 30, 60})
_FORECAST_PLUS = (0, 10, 20, 30)


class ClosureError(ValueError):
    """Raised by closure() for invalid keys; ``.code`` matches openapi Error.error."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail


def _load_capacity() -> dict[str, Any]:
    import yaml  # PyYAML from requirements-dev / runtime pins

    return yaml.safe_load(_CAPACITY_PATH.read_text(encoding="utf-8"))


def _snowdrift_constants() -> tuple[float, int, int, int, float]:
    cap = _load_capacity()
    sd = cap.get("snowdrift", cap)
    spacing = sd.get("spacing_m", 35)
    if isinstance(spacing, dict):
        spacing_m = float(spacing.get("value", 35))
    else:
        spacing_m = float(spacing)
    step_s = int(sd.get("step_s", 10))
    frame_every_s = int(sd.get("frame_every_s", 60))
    horizon_min = int(sd.get("horizon_min", 60))
    discharge = sd.get("discharge", {}).get("core", {})
    factor = float(discharge.get("factor", 1.5))
    return spacing_m, step_s, frame_every_s, horizon_min, factor


def _iter_trip_ids(trips: object) -> list[str]:
    """Enumerate tram trip ids from a StopTimes-like object.

    Contract gap: module-interfaces.md StopTimes has no list method. Duck-types
    ``trip_ids`` (attr or zero-arg method), then an iterable of strings.
    """
    if trips is None:
        return []
    trip_ids = getattr(trips, "trip_ids", None)
    if callable(trip_ids):
        trip_ids = trip_ids()
    if trip_ids is not None and not isinstance(trip_ids, (str, bytes)):
        out = [str(t) for t in trip_ids]
        out.sort()
        return out
    if isinstance(trips, dict):
        out = [str(t) for t in trips.keys()]
        out.sort()
        return out
    # Last resort: object is an iterable of trip id strings.
    try:
        out = [str(t) for t in trips]  # type: ignore[arg-type]
        if out and all(isinstance(t, str) for t in out):
            out.sort()
            return out
    except TypeError:
        pass
    raise TypeError(
        "StopTimes has no trip_ids; cannot enumerate trips for snowdrift "
        "(contract gap: module-interfaces.md StopTimes)"
    )


def _line_of_trip(trip_id: str, edge_lines: list[str] | None = None) -> str:
    head = trip_id.split("_", 1)[0]
    if head:
        if edge_lines and head not in edge_lines:
            # Prefer a graph line when the trip prefix is not among them.
            if len(edge_lines) == 1:
                return edge_lines[0]
        return head
    if edge_lines:
        return edge_lines[0]
    return "?"


def _edge_index(graph: dict) -> dict[str, dict]:
    edges = graph.get("edges") or []
    return {e["id"]: e for e in edges}


def _peak_flow(edge: dict) -> float:
    rates = edge.get("trams_per_h") or [0] * 24
    return float(max(rates) if rates else 0.0)


@dataclass
class _Leg:
    edge_id: str
    enter_s: int  # seconds after midnight + delay
    travel_s: int
    line: str


@dataclass
class _Tram:
    trip_id: str
    line: str
    legs: list[_Leg]
    leg_i: int = 0
    # When traversing: epoch-second when the current leg was entered.
    entered_at: int | None = None
    # Waiting to enter legs[leg_i].
    waiting: bool = False
    finished: bool = False
    # Arrival at last stop inside the horizon (seconds after midnight + delay base).
    arrival_s: int | None = None


@dataclass
class _SimState:
    trams: list[_Tram]
    occ: dict[str, int] = field(default_factory=dict)
    # Fractional discharge tokens per blocked edge after release.
    discharge_tokens: dict[str, float] = field(default_factory=dict)


def _build_trams(
    graph: dict,
    trips: object,
    delays: dict[str, int],
    t0_midnight_s: int,
) -> list[_Tram]:
    """Build trams whose schedule intersects [t0, t0+horizon] in midnight-seconds."""
    edges = _edge_index(graph)
    spacing_m, step_s, _fe, horizon_min, _f = _snowdrift_constants()
    del spacing_m
    horizon_s = horizon_min * 60
    t0_s = t0_midnight_s
    t1_s = t0_s + horizon_s
    trams: list[_Tram] = []
    for trip_id in _iter_trip_ids(trips):
        delay = int(delays.get(trip_id, 0) or 0)
        try:
            stops = trips.trip_stops(trip_id)  # type: ignore[attr-defined]
        except Exception:
            continue
        if not stops or len(stops) < 2:
            continue
        stops = sorted(stops, key=lambda x: x[0])
        legs: list[_Leg] = []
        for i in range(len(stops) - 1):
            _seq, a_id, _arr, dep = stops[i]
            _seq2, b_id, arr2, _dep2 = stops[i + 1]
            eid = f"{a_id}>{b_id}"
            edge = edges.get(eid)
            if edge is None:
                continue
            enter_s = int(dep) + delay
            exit_s = int(arr2) + delay
            travel_s = max(int(exit_s - enter_s), step_s)
            line = _line_of_trip(trip_id, list(edge.get("lines") or []))
            legs.append(_Leg(edge_id=eid, enter_s=enter_s, travel_s=travel_s, line=line))
        if not legs:
            continue
        # Skip trips that finish before t0 or start after horizon.
        if legs[-1].enter_s + legs[-1].travel_s < t0_s:
            continue
        if legs[0].enter_s > t1_s:
            continue
        line0 = legs[0].line
        trams.append(_Tram(trip_id=trip_id, line=line0, legs=legs))
    trams.sort(key=lambda t: t.trip_id)
    return trams


def _init_positions(state: _SimState, now_s: int, edges: dict[str, dict]) -> None:
    """Place trams that should already be on an edge or waiting at ``now_s``."""
    for tram in state.trams:
        if tram.finished:
            continue
        # Find the first leg not yet completed at now_s.
        while tram.leg_i < len(tram.legs):
            leg = tram.legs[tram.leg_i]
            done_at = leg.enter_s + leg.travel_s
            if now_s >= done_at:
                tram.leg_i += 1
                continue
            break
        if tram.leg_i >= len(tram.legs):
            tram.finished = True
            tram.arrival_s = tram.legs[-1].enter_s + tram.legs[-1].travel_s
            continue
        leg = tram.legs[tram.leg_i]
        if now_s < leg.enter_s:
            # Not yet due to enter; waiting starts at enter_s during the loop.
            continue
        # Due to be on this edge (or waiting if blocked/full — handled at first step).
        eid = leg.edge_id
        cap = int(edges[eid]["storage"]) if eid in edges else 1
        if state.occ.get(eid, 0) < cap:
            state.occ[eid] = state.occ.get(eid, 0) + 1
            tram.entered_at = leg.enter_s
            tram.waiting = False
        else:
            tram.waiting = True
            tram.entered_at = None


def _snapshot_held(
    state: _SimState,
    m: int,
    spacing_m: float,
) -> dict[str, Any]:
    edge_held: dict[str, int] = {}
    lines: set[str] = set()
    for tram in state.trams:
        if tram.finished or not tram.waiting:
            continue
        if tram.leg_i >= len(tram.legs):
            continue
        eid = tram.legs[tram.leg_i].edge_id
        edge_held[eid] = edge_held.get(eid, 0) + 1
        lines.add(tram.line)
    held = sum(edge_held.values())
    return {
        "m": m,
        "held": held,
        "edges": dict(sorted(edge_held.items())),
        "lines": sorted(lines),
        "queue_m": float(held) * float(spacing_m),
        "modelled": True,
    }


def snowdrift(
    graph: dict,
    trips: object,
    delays: dict[str, int],
    blocked_edges: list[str],
    t0: int,
    block_min: int | None,
) -> list[dict]:
    """Deterministic queue sim; one frame per minute for the 60 min horizon (61 frames)."""
    spacing_m, step_s, frame_every_s, horizon_min, discharge_factor = _snowdrift_constants()
    edges = _edge_index(graph)
    blocked = set(blocked_edges or [])
    # Convert t0 epoch -> seconds after Prague service-date midnight.
    t0_dt = datetime.fromtimestamp(int(t0), tz=_PRAGUE)
    midnight = datetime(t0_dt.year, t0_dt.month, t0_dt.day, tzinfo=_PRAGUE)
    t0_s = int((t0_dt - midnight).total_seconds())
    release_s: int | None
    if not blocked:
        release_s = t0_s  # irrelevant
    elif block_min is None:
        release_s = None  # blocked for the whole horizon
    else:
        release_s = t0_s + int(block_min) * 60

    peak = {eid: _peak_flow(edges[eid]) for eid in blocked if eid in edges}
    # Entries allowed per step after release.
    per_step = {
        eid: (discharge_factor * peak.get(eid, 0.0) / 3600.0) * step_s for eid in blocked
    }

    delays = delays or {}
    trams = _build_trams(graph, trips, delays, t0_s)
    state = _SimState(trams=trams)
    _init_positions(state, t0_s, edges)

    frames: list[dict] = []
    horizon_s = horizon_min * 60
    n_steps = horizon_s // step_s
    frame_every_steps = max(frame_every_s // step_s, 1)

    def edge_blocked(eid: str, now_s: int) -> bool:
        if eid not in blocked:
            return False
        if release_s is None:
            return True
        return now_s < release_s

    def try_enter(tram: _Tram, now_s: int, entries_left: dict[str, float]) -> bool:
        leg = tram.legs[tram.leg_i]
        eid = leg.edge_id
        if eid not in edges:
            # Skip unknown edge.
            tram.leg_i += 1
            if tram.leg_i >= len(tram.legs):
                tram.finished = True
                tram.arrival_s = now_s
                tram.waiting = False
            return False
        if edge_blocked(eid, now_s):
            tram.waiting = True
            return False
        # Post-release discharge limit while a queue remains for this edge.
        if eid in blocked and release_s is not None and now_s >= release_s:
            waiting_for = sum(
                1
                for x in state.trams
                if x.waiting and x.leg_i < len(x.legs) and x.legs[x.leg_i].edge_id == eid
            )
            if waiting_for > 0:
                if entries_left.get(eid, 0.0) < 1.0 - 1e-12:
                    tram.waiting = True
                    return False
        cap = int(edges[eid]["storage"])
        if state.occ.get(eid, 0) >= cap:
            tram.waiting = True
            return False
        state.occ[eid] = state.occ.get(eid, 0) + 1
        tram.entered_at = now_s
        tram.waiting = False
        if eid in blocked and release_s is not None and now_s >= release_s:
            entries_left[eid] = entries_left.get(eid, 0.0) - 1.0
        return True

    # Frame 0 at t0.
    frames.append(_snapshot_held(state, 0, spacing_m))

    for step in range(1, n_steps + 1):
        now_s = t0_s + step * step_s
        entries_left = {
            eid: state.discharge_tokens.get(eid, 0.0) + per_step.get(eid, 0.0)
            for eid in blocked
        }

        # 1) Advance / complete traversals.
        for tram in state.trams:
            if tram.finished or tram.waiting or tram.entered_at is None:
                continue
            leg = tram.legs[tram.leg_i]
            if now_s >= tram.entered_at + leg.travel_s:
                # Leave edge.
                eid = leg.edge_id
                state.occ[eid] = max(0, state.occ.get(eid, 0) - 1)
                tram.leg_i += 1
                tram.entered_at = None
                if tram.leg_i >= len(tram.legs):
                    tram.finished = True
                    tram.arrival_s = now_s
                    tram.waiting = False
                else:
                    # Immediately try next edge; else wait.
                    next_leg = tram.legs[tram.leg_i]
                    if now_s >= next_leg.enter_s:
                        if not try_enter(tram, now_s, entries_left):
                            tram.waiting = True
                    else:
                        tram.waiting = False  # not yet due

        # 2) Start or resume waiting trams that are due.
        for tram in state.trams:
            if tram.finished:
                continue
            if tram.entered_at is not None:
                continue
            if tram.leg_i >= len(tram.legs):
                tram.finished = True
                continue
            leg = tram.legs[tram.leg_i]
            if now_s < leg.enter_s:
                tram.waiting = False
                continue
            if not try_enter(tram, now_s, entries_left):
                tram.waiting = True

        for eid in blocked:
            state.discharge_tokens[eid] = max(0.0, entries_left.get(eid, 0.0))

        if step % frame_every_steps == 0:
            m = step // frame_every_steps
            if m <= horizon_min:
                frames.append(_snapshot_held(state, m, spacing_m))

    # Ensure exactly horizon_min+1 frames (0..horizon_min).
    while len(frames) < horizon_min + 1:
        frames.append(_snapshot_held(state, len(frames), spacing_m))
    if len(frames) > horizon_min + 1:
        frames = frames[: horizon_min + 1]
    return frames


def added_delay_min(
    graph: dict,
    trips: object,
    delays: dict[str, int],
    blocked_edges: list[str],
    t0: int,
    block_min: int | None,
) -> float:
    """Acceptance measure: total added delay (minutes) vs the same run with no block."""
    # Re-run sim capturing arrival times — compare blocked vs empty.
    a = _arrival_map(graph, trips, delays, blocked_edges, t0, block_min)
    b = _arrival_map(graph, trips, delays, [], t0, block_min)
    total = 0.0
    for trip_id, arr_a in a.items():
        arr_b = b.get(trip_id)
        if arr_a is None or arr_b is None:
            continue
        total += max(0.0, (arr_a - arr_b) / 60.0)
    return round(total + 1e-12, 1)


def _arrival_map(
    graph: dict,
    trips: object,
    delays: dict[str, int],
    blocked_edges: list[str],
    t0: int,
    block_min: int | None,
) -> dict[str, int | None]:
    """Run a silent sim and return trip_id -> arrival_s (midnight seconds) inside horizon."""
    spacing_m, step_s, _fe, horizon_min, discharge_factor = _snowdrift_constants()
    del spacing_m
    edges = _edge_index(graph)
    blocked = set(blocked_edges or [])
    t0_dt = datetime.fromtimestamp(int(t0), tz=_PRAGUE)
    midnight = datetime(t0_dt.year, t0_dt.month, t0_dt.day, tzinfo=_PRAGUE)
    t0_s = int((t0_dt - midnight).total_seconds())
    if not blocked:
        release_s: int | None = t0_s
    elif block_min is None:
        release_s = None
    else:
        release_s = t0_s + int(block_min) * 60
    peak = {eid: _peak_flow(edges[eid]) for eid in blocked if eid in edges}
    per_step = {
        eid: (discharge_factor * peak.get(eid, 0.0) / 3600.0) * step_s for eid in blocked
    }
    delays = delays or {}
    trams = _build_trams(graph, trips, delays, t0_s)
    state = _SimState(trams=trams)
    _init_positions(state, t0_s, edges)
    horizon_s = horizon_min * 60
    n_steps = horizon_s // step_s

    def edge_blocked(eid: str, now_s: int) -> bool:
        if eid not in blocked:
            return False
        if release_s is None:
            return True
        return now_s < release_s

    def try_enter(tram: _Tram, now_s: int, entries_left: dict[str, float]) -> bool:
        leg = tram.legs[tram.leg_i]
        eid = leg.edge_id
        if eid not in edges:
            tram.leg_i += 1
            if tram.leg_i >= len(tram.legs):
                tram.finished = True
                tram.arrival_s = now_s
                tram.waiting = False
            return False
        if edge_blocked(eid, now_s):
            tram.waiting = True
            return False
        if eid in blocked and release_s is not None and now_s >= release_s:
            waiting_for = sum(
                1
                for x in state.trams
                if x.waiting and x.leg_i < len(x.legs) and x.legs[x.leg_i].edge_id == eid
            )
            if waiting_for > 0 and entries_left.get(eid, 0.0) < 1.0 - 1e-12:
                tram.waiting = True
                return False
        cap = int(edges[eid]["storage"])
        if state.occ.get(eid, 0) >= cap:
            tram.waiting = True
            return False
        state.occ[eid] = state.occ.get(eid, 0) + 1
        tram.entered_at = now_s
        tram.waiting = False
        if eid in blocked and release_s is not None and now_s >= release_s:
            entries_left[eid] = entries_left.get(eid, 0.0) - 1.0
        return True

    for step in range(1, n_steps + 1):
        now_s = t0_s + step * step_s
        entries_left = {
            eid: state.discharge_tokens.get(eid, 0.0) + per_step.get(eid, 0.0)
            for eid in blocked
        }
        for tram in state.trams:
            if tram.finished or tram.waiting or tram.entered_at is None:
                continue
            leg = tram.legs[tram.leg_i]
            if now_s >= tram.entered_at + leg.travel_s:
                eid = leg.edge_id
                state.occ[eid] = max(0, state.occ.get(eid, 0) - 1)
                tram.leg_i += 1
                tram.entered_at = None
                if tram.leg_i >= len(tram.legs):
                    tram.finished = True
                    tram.arrival_s = now_s
                    tram.waiting = False
                else:
                    next_leg = tram.legs[tram.leg_i]
                    if now_s >= next_leg.enter_s:
                        if not try_enter(tram, now_s, entries_left):
                            tram.waiting = True
        for tram in state.trams:
            if tram.finished or tram.entered_at is not None:
                continue
            if tram.leg_i >= len(tram.legs):
                tram.finished = True
                continue
            leg = tram.legs[tram.leg_i]
            if now_s < leg.enter_s:
                tram.waiting = False
                continue
            if not try_enter(tram, now_s, entries_left):
                tram.waiting = True
        for eid in blocked:
            state.discharge_tokens[eid] = max(0.0, entries_left.get(eid, 0.0))

    return {tram.trip_id: tram.arrival_s for tram in state.trams}


def expand_target(graph: dict, target: str) -> tuple[str, list[str]]:
    """Return (target_kind, sorted blocked_edges). Raises ClosureError on bad targets."""
    edges = _edge_index(graph)
    stops = graph.get("stops") or []
    if ">" in target and not target.startswith("area:"):
        if target not in edges:
            raise ClosureError("unknown_target", f"Unknown edge target {target!r}.")
        return "edge", [target]
    if target.startswith("area:"):
        area_key = target
        platforms = [s["id"] for s in stops if s.get("area_key") == area_key]
        if not platforms:
            raise ClosureError("unknown_target", f"Unknown stop-area target {target!r}.")
        platform_set = set(platforms)
        blocked = sorted(
            e["id"] for e in (graph.get("edges") or []) if e.get("from") in platform_set
        )
        return "stop_area", blocked
    raise ClosureError("unknown_target", f"Invalid target {target!r}.")


def _parse_mark_t(t: str) -> datetime:
    if t == "now":
        raise ClosureError("bad_t", "t=now must be redirected by the API before closure().")
    try:
        dt = datetime.strptime(t, "%Y%m%dT%H%M").replace(tzinfo=_PRAGUE)
    except ValueError as exc:
        raise ClosureError("bad_t", f"Invalid t mark {t!r}.") from exc
    return dt


def closure(
    t: str,
    target: str,
    minutes: int,
    delays: dict[str, int] | None = None,
) -> dict:
    """ClosureResponse for GET /api/closure/{t}/{target}/{minutes}."""
    if minutes not in _BLOCK_MINUTES:
        raise ClosureError("bad_minutes", f"minutes must be one of {sorted(_BLOCK_MINUTES)}.")
    mark = _parse_mark_t(t)
    t0 = int(mark.timestamp())
    # Lazy imports: L2 owns these; available after foundation + L2 merge.
    from sim.graph import today_graph  # type: ignore
    from sim.timetable import today_stop_times  # type: ignore

    graph = today_graph()
    trips = today_stop_times()
    target_kind, blocked_edges = expand_target(graph, target)
    delay_map = dict(delays or {})
    delay_source = "live" if delay_map else "timetable"
    frames_raw = snowdrift(graph, trips, delay_map, blocked_edges, t0, minutes)
    # Null check: same run with no block → 0 added delay.
    null_delay = added_delay_min(graph, trips, delay_map, [], t0, minutes)
    frames = [_closure_frame(fr) for fr in frames_raw]
    return {
        "t": t,
        "target": target,
        "target_kind": target_kind,
        "block_min": minutes,
        "modelled": True,
        "delay_source": delay_source,
        "blocked_edges": blocked_edges,
        "frames": frames,
        "null_check": {"added_delay_min": float(null_delay)},
    }


def _closure_frame(fr: dict) -> dict:
    edges_dict: dict[str, int] = fr.get("edges") or {}
    pairs = [[eid, n] for eid, n in sorted(edges_dict.items()) if n >= 1]
    return {
        "m": int(fr["m"]),
        "held": int(fr["held"]),
        "edges": pairs,
        "lines": list(fr.get("lines") or []),
        "queue_m": float(fr.get("queue_m") or 0.0),
    }


def closure_gz(
    t: str,
    target: str,
    minutes: int,
    delays: dict[str, int] | None = None,
) -> bytes:
    body = closure(t, target, minutes, delays=delays)
    return gzip.compress(json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))


def jam_forecast(
    jam_key: str,
    t_detect: int,
    graph: dict,
    trips: object,
    delays: dict[str, int] | None,
) -> list[dict]:
    """Four ForecastFrame dicts at plus_min 0/10/20/30; edges as plain sorted ids."""
    delay_map = dict(delays or {})
    frames = snowdrift(graph, trips, delay_map, [jam_key], int(t_detect), 30)
    by_m = {int(fr["m"]): fr for fr in frames}
    out: list[dict] = []
    for plus in _FORECAST_PLUS:
        fr = by_m[plus]
        edges_dict: dict[str, int] = fr.get("edges") or {}
        out.append(
            {
                "plus_min": plus,
                "held": int(fr["held"]),
                "edges": sorted(edges_dict.keys()),
                "lines": list(fr.get("lines") or []),
                "queue_m": float(fr.get("queue_m") or 0.0),
            }
        )
    return out


def resolve_presets(graph: dict) -> list[dict]:
    """Preset list of derived.json from contracts/presets.json + busiest edges."""
    raw = json.loads(_PRESETS_PATH.read_text(encoding="utf-8"))
    edges = list(graph.get("edges") or [])
    by_names: dict[tuple[str, str], list[dict]] = {}
    for e in edges:
        key = (e.get("from_name") or "", e.get("to_name") or "")
        by_names.setdefault(key, []).append(e)

    def pick_edge(candidates: list[dict]) -> dict:
        def score(e: dict) -> tuple:
            rates = e.get("trams_per_h") or [0] * 24
            h17 = float(rates[17]) if len(rates) > 17 else 0.0
            return (-h17, e["id"])

        return sorted(candidates, key=score)[0]

    used: set[str] = set()
    out: list[dict] = []
    for preset in raw.get("presets") or []:
        names = preset.get("target_stop_names") or []
        if len(names) != 2:
            continue
        candidates = by_names.get((names[0], names[1]), [])
        if not candidates:
            continue
        edge = pick_edge(candidates)
        used.add(edge["id"])
        rates = edge.get("trams_per_h") or [0] * 24
        h17 = int(rates[17]) if len(rates) > 17 else 0
        out.append(
            {
                "id": preset["id"],
                "label": preset["label"],
                "target_kind": "edge",
                "target": edge["id"],
                "minutes": int(preset.get("minutes", 30)),
                "trams_per_h": h17,
                "lines_n": len(edge.get("lines") or []),
            }
        )

    gen = raw.get("generate") or {}
    n = int(gen.get("n", 10))
    minutes = int(gen.get("minutes", 30))
    id_pattern = gen.get("id_pattern", "busy-{rank}")
    label_pattern = gen.get("label_pattern", "{from_name} to {to_name}")

    def busy_key(e: dict) -> tuple:
        rates = e.get("trams_per_h") or [0] * 24
        h17 = float(rates[17]) if len(rates) > 17 else 0.0
        return (-h17, e["id"])

    ranked = [e for e in sorted(edges, key=busy_key) if e["id"] not in used]
    rank = 1
    for edge in ranked:
        if rank > n:
            break
        rates = edge.get("trams_per_h") or [0] * 24
        h17 = int(rates[17]) if len(rates) > 17 else 0
        out.append(
            {
                "id": id_pattern.format(rank=rank),
                "label": label_pattern.format(
                    from_name=edge.get("from_name") or "",
                    to_name=edge.get("to_name") or "",
                ),
                "target_kind": "edge",
                "target": edge["id"],
                "minutes": minutes,
                "trams_per_h": h17,
                "lines_n": len(edge.get("lines") or []),
            }
        )
        used.add(edge["id"])
        rank += 1
    return out
