"""Golden tests for contracts/detector.yaml CORE vectors (no network)."""

from __future__ import annotations

from copy import deepcopy

import pytest

from monitor.detector import empty_state, step
from monitor.flags import tram_flags_list, vehicle_kind
from monitor.health import get_detector_config, set_detector_config_override
from monitor.types import StepContext
from tests.monitor.conftest import (
    FakeMatcher,
    FakeStopTimes,
    default_graph,
    make_row,
    t0_epoch,
    veh_id,
)


def _is_stretch(row: dict) -> bool:
    return row.get("tier") == "STRETCH" or row.get("stretch_row") is not None


def _core_expect(vec: dict) -> list[dict]:
    return [e for e in (vec.get("expect") or []) if not _is_stretch(e)]


def _parse_fixes(vec: dict, t0: int, graph: dict) -> list[dict]:
    """Expand vector fixes into concrete fix dicts."""
    raw = vec.get("fixes")
    if isinstance(raw, str):
        # Handled by specialized runners (V12/V13/V14…).
        return []
    out = []
    for fx in raw or []:
        kind = "bus" if str(fx.get("veh", "")).startswith("B") and vec.get("id") == "V13" else "tram"
        if vec.get("id") == "V13":
            kind = "bus"
        line = fx.get("line", "SYN1")
        kwargs = {
            "t": int(fx["t"]),
            "t0": t0,
            "veh": str(fx["veh"]),
            "edge": fx.get("edge") or "SYN_A>SYN_B",
            "pos_m": float(fx.get("pos_m") or 0),
            "line": line,
            "kind": kind,
        }
        if "current_stop_sequence" in fx:
            kwargs["current_stop_sequence"] = int(fx["current_stop_sequence"])
        if fx.get("at_last_stop"):
            kwargs["at_last_stop"] = True
        setup = vec.get("setup") or {}
        if isinstance(setup, dict) and "scheduled_departure_t" in setup:
            kwargs["scheduled_departure_ts"] = t0 + int(setup["scheduled_departure_t"])
        out.append(make_row(**kwargs))
    return out


def _setup_graph(vec: dict) -> dict:
    setup = vec.get("setup") or {}
    extra_edges = None
    extra_names = None
    if isinstance(setup, dict):
        extra_edges = setup.get("extra_edges")
        extra_names = setup.get("extra_stop_names")
    return default_graph(extra_edges, extra_names)


def _apply_hold_override(vec: dict) -> None:
    setup = vec.get("setup") or {}
    if not isinstance(setup, dict):
        return
    hold = setup.get("treat_as_listed_in_scheduled_holds")
    if not hold:
        return
    cfg = deepcopy(get_detector_config())
    holds = list(cfg.get("scheduled_holds") or [])
    holds.append(dict(hold))
    cfg["scheduled_holds"] = holds
    set_detector_config_override(cfg)


def _run_timeline(
    fixes: list[dict],
    t0: int,
    matcher: FakeMatcher,
    stop_times: FakeStopTimes,
    *,
    end_t: int | None = None,
    gaps: list[tuple[int, int]] | None = None,
    feed_ok: bool = True,
) -> tuple[dict, list[dict]]:
    """Step every 10 s; only listed fixes are fresh."""
    by_t: dict[int, list[dict]] = {}
    for row in fixes:
        t = int(row["vehicle_ts"]) - t0
        by_t.setdefault(t, []).append(row)
        matcher.set_fix(row["vehicle_id"], int(row["vehicle_ts"]), row["edge"], float(row["pos_m"]))

    if end_t is None:
        end_t = max(by_t) if by_t else 0

    last_rows: dict[str, dict] = {}
    state = empty_state()
    all_events: list[dict] = []
    gap_ends = {to_t for (_fr, to_t) in (gaps or [])}

    for t in range(0, end_t + 1, 10):
        # Skip interior of gaps (no snapshots).
        in_gap = False
        for fr, to in gaps or []:
            if fr < t < to:
                in_gap = True
                break
        if in_gap:
            continue

        fresh = by_t.get(t, [])
        for r in fresh:
            last_rows[r["vehicle_id"]] = dict(r)

        # Build snapshot: fresh rows + repeats of others (same vehicle_ts → not fresh).
        snap = []
        fresh_ids = {r["vehicle_id"] for r in fresh}
        for r in fresh:
            snap.append(r)
        for vid, r in last_rows.items():
            if vid not in fresh_ids:
                rep = dict(r)
                rep["snapshot_ts"] = t0 + t
                # keep old vehicle_ts so not fresh
                snap.append(rep)

        gap_before = t in gap_ends or (gaps and any(to == t for _fr, to in gaps))
        # V10: first snapshot after gap has gap_before.
        if gaps:
            for fr, to in gaps:
                if t == to or (t > fr and t == min(x for x in by_t if x >= to)):
                    # mark only the first post-gap tick
                    pass
        gap_before = False
        if gaps:
            for fr, to in gaps:
                # first tick at or after `to`
                if t >= to and (t - 10 < to or t == to):
                    gap_before = True

        ctx = StepContext(
            snapshot_ts=t0 + t,
            feed_ok=feed_ok,
            gap_before=gap_before,
            matcher=matcher,
            stop_times=stop_times,
            delays={},
        )
        state, events = step(state, snap, ctx)
        for ev in events:
            data = dict(ev.get("data") or {})
            data["_t"] = t
            all_events.append(data)
    return state, all_events


def _event_at(events: list[dict], t: int, etype: str, jam_key: str | None = None) -> dict | None:
    for e in events:
        if e.get("_t") == t and e.get("type") == etype:
            if jam_key is None or e.get("jam_key") == jam_key:
                return e
    return None


def _events_in_window(events: list[dict], t0w: int, t1w: int, etype: str, jam_key: str | None = None) -> list[dict]:
    out = []
    for e in events:
        tt = e.get("_t")
        if tt is None:
            continue
        if t0w <= tt <= t1w and e.get("type") == etype:
            if jam_key is None or e.get("jam_key") == jam_key:
                out.append(e)
    return out


def test_v01_lone_tram_flag(detector_cfg):
    vec = next(v for v in detector_cfg["test_vectors"]["vectors"] if v["id"] == "V01")
    t0 = t0_epoch()
    graph = _setup_graph(vec)
    matcher = FakeMatcher(graph)
    fixes = _parse_fixes(vec, t0, graph)
    state, events = _run_timeline(fixes, t0, matcher, FakeStopTimes(), end_t=600)
    jam_events = [e for e in events if e.get("type") in ("incident", "growing", "clearing", "cleared", "watch")]
    assert jam_events == []
    flags = tram_flags_list(state)
    assert any(f["vehicle_id"] == veh_id("H") and f["still_s"] >= 600 for f in flags)
    # No flag before 600
    state_early, _ = _run_timeline(fixes, t0, FakeMatcher(graph), FakeStopTimes(), end_t=510)
    assert tram_flags_list(state_early) == []


def test_v02_before_scheduled_departure(detector_cfg):
    vec = next(v for v in detector_cfg["test_vectors"]["vectors"] if v["id"] == "V02")
    t0 = t0_epoch()
    graph = _setup_graph(vec)
    matcher = FakeMatcher(graph)
    fixes = _parse_fixes(vec, t0, graph)
    state, events = _run_timeline(fixes, t0, matcher, FakeStopTimes(), end_t=400)
    assert [e for e in events if e.get("type") == "incident"] == []
    assert tram_flags_list(state) == []


def test_v03_lone_at_stop_after_dep(detector_cfg):
    vec = next(v for v in detector_cfg["test_vectors"]["vectors"] if v["id"] == "V03")
    t0 = t0_epoch()
    graph = _setup_graph(vec)
    matcher = FakeMatcher(graph)
    fixes = _parse_fixes(vec, t0, graph)
    state, events = _run_timeline(fixes, t0, matcher, FakeStopTimes(), end_t=690)
    assert [e for e in events if e.get("type") == "incident"] == []
    flags = tram_flags_list(state)
    assert len(flags) == 1
    assert flags[0]["still_s"] >= 600
    # No flag at 600 (only 510 s since dep at 90)
    state_600, _ = _run_timeline(fixes, t0, FakeMatcher(graph), FakeStopTimes(), end_t=600)
    assert tram_flags_list(state_600) == []


def test_v04_stall_one_follower(detector_cfg):
    vec = next(v for v in detector_cfg["test_vectors"]["vectors"] if v["id"] == "V04")
    t0 = t0_epoch()
    graph = _setup_graph(vec)
    matcher = FakeMatcher(graph)
    fixes = _parse_fixes(vec, t0, graph)
    state, events = _run_timeline(fixes, t0, matcher, FakeStopTimes(), end_t=240)
    ev = _event_at(events, 240, "incident", "SYN_A>SYN_B")
    assert ev is not None, events
    assert ev["n_queued"] == 1
    assert set(ev["signals"]) == {"E1", "E2"}
    assert ev["level"] == "minor"
    jams = [j for j in state["jams"].values() if j["jam_key"] == "SYN_A>SYN_B"]
    assert len(jams) == 1
    assert jams[0]["level"] == "minor"


def test_v06_scheduled_hold(detector_cfg):
    vec = next(v for v in detector_cfg["test_vectors"]["vectors"] if v["id"] == "V06")
    t0 = t0_epoch("01:00")
    _apply_hold_override(vec)
    graph = _setup_graph(vec)
    matcher = FakeMatcher(graph)
    fixes = _parse_fixes(vec, t0, graph)
    state, events = _run_timeline(fixes, t0, matcher, FakeStopTimes(), end_t=480)
    assert [e for e in events if e.get("type") == "incident"] == []


def test_v07_silence_no_signal(detector_cfg):
    vec = next(v for v in detector_cfg["test_vectors"]["vectors"] if v["id"] == "V07")
    t0 = t0_epoch()
    graph = _setup_graph(vec)
    matcher = FakeMatcher(graph)
    fixes = _parse_fixes(vec, t0, graph)
    state, events = _run_timeline(fixes, t0, matcher, FakeStopTimes(), end_t=700)
    assert [e for e in events if e.get("type") == "incident"] == []
    # At t=380 vehicle should be NO_SIGNAL
    # Re-run stopping at 380
    state380, _ = _run_timeline(fixes, t0, FakeMatcher(graph), FakeStopTimes(), end_t=380)
    assert veh_id("H") in state380.get("no_signal", [])


def test_v08_growing_clearing_cleared(detector_cfg):
    vec = next(v for v in detector_cfg["test_vectors"]["vectors"] if v["id"] == "V08")
    t0 = t0_epoch()
    graph = _setup_graph(vec)
    matcher = FakeMatcher(graph)
    fixes = _parse_fixes(vec, t0, graph)
    state, events = _run_timeline(fixes, t0, matcher, FakeStopTimes(), end_t=840)
    assert _event_at(events, 240, "incident", "SYN_A>SYN_B")
    grow = _event_at(events, 400, "growing", "SYN_A>SYN_B")
    assert grow is not None
    assert grow["n_queued"] == 2
    assert grow["level"] == "major"
    assert _event_at(events, 560, "clearing", "SYN_A>SYN_B")
    cleared = _events_in_window(events, 780, 840, "cleared", "SYN_A>SYN_B")
    assert cleared, events
    jam = next(j for j in state["jams"].values() if j["jam_key"] == "SYN_A>SYN_B")
    assert jam["level"] == "major"  # never drops
    assert jam.get("owner") is True


def test_v09_reopen_cooldown(detector_cfg):
    vec08 = next(v for v in detector_cfg["test_vectors"]["vectors"] if v["id"] == "V08")
    vec09 = next(v for v in detector_cfg["test_vectors"]["vectors"] if v["id"] == "V09")
    t0 = t0_epoch()
    graph = _setup_graph(vec08)
    matcher = FakeMatcher(graph)
    fixes = _parse_fixes(vec08, t0, graph) + _parse_fixes(vec09, t0, graph)
    state, events = _run_timeline(fixes, t0, matcher, FakeStopTimes(), end_t=1140)
    reopen = _event_at(events, 1140, "incident", "SYN_A>SYN_B")
    assert reopen is not None
    assert reopen.get("reopened") is True
    # Same jam_id time t=240
    assert "@" in reopen["jam_id"]
    assert reopen["jam_id"].endswith("Z")
    first = _event_at(events, 240, "incident", "SYN_A>SYN_B")
    assert first["jam_id"] == reopen["jam_id"]


def test_v10_gap_resets_clocks(detector_cfg):
    vec = next(v for v in detector_cfg["test_vectors"]["vectors"] if v["id"] == "V10")
    t0 = t0_epoch()
    graph = _setup_graph(vec)
    matcher = FakeMatcher(graph)
    fixes = _parse_fixes(vec, t0, graph)
    gaps = [(160, 520)]
    state, events = _run_timeline(fixes, t0, matcher, FakeStopTimes(), end_t=610, gaps=gaps)
    assert [e for e in events if e.get("type") == "incident"] == []
    assert tram_flags_list(state) == []


def test_v11_first_last_stop(detector_cfg):
    vec = next(v for v in detector_cfg["test_vectors"]["vectors"] if v["id"] == "V11")
    t0 = t0_epoch()
    graph = _setup_graph(vec)
    matcher = FakeMatcher(graph)
    fixes = _parse_fixes(vec, t0, graph)
    state, events = _run_timeline(fixes, t0, matcher, FakeStopTimes(), end_t=600)
    assert [e for e in events if e.get("type") == "incident"] == []
    assert tram_flags_list(state) == []


def test_v12_mass_event(detector_cfg):
    t0 = t0_epoch()
    extra = {}
    names = {}
    for i in range(1, 7):
        a, b = f"SYN_M{i}", f"SYN_N{i}"
        z = f"SYN_Z{i}"
        extra[f"{z}>{a}"] = {"length_m": 600, "next": [f"{a}>{b}"], "from_name": f"{z}_NAME", "to_name": f"{a}_NAME"}
        extra[f"{a}>{b}"] = {"length_m": 600, "next": [], "from_name": f"{a}_NAME", "to_name": f"{b}_NAME"}
        names.update({z: f"{z}_NAME", a: f"{a}_NAME", b: f"{b}_NAME"})
    graph = default_graph(extra, names)
    matcher = FakeMatcher(graph)
    # V04 pattern on six edges
    fixes = []
    for i in range(1, 7):
        a, b, z = f"SYN_M{i}", f"SYN_N{i}", f"SYN_Z{i}"
        h, f1 = f"H{i}", f"F{i}"
        pattern = [
            (0, h, f"{a}>{b}", 300, "SYN1"),
            (60, f1, f"{z}>{a}", 500, "SYN2"),
            (80, h, f"{a}>{b}", 300, "SYN1"),
            (120, f1, f"{z}>{a}", 500, "SYN2"),
            (150, h, f"{a}>{b}", 300, "SYN1"),
            (180, f1, f"{z}>{a}", 500, "SYN2"),
            (240, h, f"{a}>{b}", 300, "SYN1"),
        ]
        for t, veh, edge, pos, line in pattern:
            fixes.append(make_row(t=t, t0=t0, veh=veh, edge=edge, pos_m=pos, line=line))
    state, events = _run_timeline(fixes, t0, matcher, FakeStopTimes(), end_t=240)
    incidents = [e for e in events if e.get("type") == "incident"]
    assert incidents == [], incidents


def test_v13_bus_flag(detector_cfg):
    t0 = t0_epoch()
    graph = default_graph()
    matcher = FakeMatcher(graph)
    fixes = []
    for t in range(0, 7200 + 1, 100):
        fixes.append(
            make_row(
                t=t,
                t0=t0,
                veh="SYNB",
                edge="SYN_A>SYN_B",
                pos_m=0,
                line="100",
                kind="bus",
            )
        )
    state, events = _run_timeline(fixes, t0, matcher, FakeStopTimes(), end_t=7200)
    assert [e for e in events if e.get("type") == "incident"] == []
    assert veh_id("SYNB", "bus") in state.get("bus_flags", {})
    state_early, _ = _run_timeline(fixes, t0, FakeMatcher(graph), FakeStopTimes(), end_t=7100)
    assert veh_id("SYNB", "bus") not in state_early.get("bus_flags", {})


def test_v14_part_of_one_owner(detector_cfg):
    vec = next(v for v in detector_cfg["test_vectors"]["vectors"] if v["id"] == "V14")
    t0 = t0_epoch()
    graph = _setup_graph(vec)
    matcher = FakeMatcher(graph)
    # Two copies of V08 up to t=400
    base = [
        (0, "H", "SYN_A>SYN_B", 300, "SYN1"),
        (60, "F1", "SYN_Z>SYN_A", 500, "SYN2"),
        (80, "H", "SYN_A>SYN_B", 300, "SYN1"),
        (120, "F1", "SYN_Z>SYN_A", 500, "SYN2"),
        (150, "H", "SYN_A>SYN_B", 300, "SYN1"),
        (180, "F1", "SYN_Z>SYN_A", 500, "SYN2"),
        (240, "H", "SYN_A>SYN_B", 300, "SYN1"),
        (260, "F1", "SYN_Z>SYN_A", 500, "SYN2"),
        (280, "F2", "SYN_Z>SYN_A", 450, "SYN1"),
        (330, "H", "SYN_A>SYN_B", 300, "SYN1"),
        (340, "F2", "SYN_Z>SYN_A", 450, "SYN1"),
        (350, "F1", "SYN_Z>SYN_A", 500, "SYN2"),
        (400, "F2", "SYN_Z>SYN_A", 450, "SYN1"),
    ]
    fixes = [make_row(t=t, t0=t0, veh=v, edge=e, pos_m=p, line=ln) for t, v, e, p, ln in base]
    base2 = [
        (0, "H2", "SYN_B2>SYN_D", 300, "SYN1"),
        (60, "G1", "SYN_E>SYN_B2", 500, "SYN2"),
        (80, "H2", "SYN_B2>SYN_D", 300, "SYN1"),
        (120, "G1", "SYN_E>SYN_B2", 500, "SYN2"),
        (150, "H2", "SYN_B2>SYN_D", 300, "SYN1"),
        (180, "G1", "SYN_E>SYN_B2", 500, "SYN2"),
        (240, "H2", "SYN_B2>SYN_D", 300, "SYN1"),
        (260, "G1", "SYN_E>SYN_B2", 500, "SYN2"),
        (280, "G2", "SYN_E>SYN_B2", 450, "SYN1"),
        (330, "H2", "SYN_B2>SYN_D", 300, "SYN1"),
        (340, "G2", "SYN_E>SYN_B2", 450, "SYN1"),
        (350, "G1", "SYN_E>SYN_B2", 500, "SYN2"),
        (400, "G2", "SYN_E>SYN_B2", 450, "SYN1"),
    ]
    fixes += [make_row(t=t, t0=t0, veh=v, edge=e, pos_m=p, line=ln) for t, v, e, p, ln in base2]
    state, events = _run_timeline(fixes, t0, matcher, FakeStopTimes(), end_t=400)
    owners = [j for j in state["jams"].values() if j.get("owner")]
    attached = [j for j in state["jams"].values() if j.get("part_of")]
    assert len(owners) == 1
    assert owners[0]["jam_key"] == "SYN_A>SYN_B"
    assert len(attached) == 1
    assert attached[0]["jam_key"] == "SYN_B2>SYN_D"
    assert attached[0]["part_of"] == owners[0]["jam_id"]


def test_bus_publish_and_jamfile_helpers(tmp_path, monkeypatch):
    from monitor import bus
    from monitor.jamfile import update_jam_file

    bus._reset_for_tests()
    ev = bus.publish("jam", {"type": "incident", "jam_id": "A>B@20260101T000000Z"}, 1000)
    assert ev["seq"] == 1
    assert bus.read_since(0)[0]["seq"] == 1

    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    update_jam_file("A>B@20260101T000000Z", {"jam_id": "A>B@20260101T000000Z", "mode": "live"})
    update_jam_file("A>B@20260101T000000Z", {"kind": None})
    body = (tmp_path / "derived" / "jams" / "A>B@20260101T000000Z.json").read_text()
    assert "live" in body
