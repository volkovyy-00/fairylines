"""CORE part_of window (V15) and owner-restart (V16) vectors."""

from __future__ import annotations

from monitor.detector import empty_state, step
from monitor.types import StepContext
from tests.monitor.conftest import FakeMatcher, FakeStopTimes, default_graph, make_row, t0_epoch
from tests.monitor.test_detector_vectors import _event_at, _run_timeline


def _v08_pattern(t0: int, *, head: str, f1: str, f2: str, head_edge: str, behind_edge: str, shift: int = 0):
    rows = []
    pattern = [
        (0, head, head_edge, 300, "SYN1"),
        (60, f1, behind_edge, 500, "SYN2"),
        (80, head, head_edge, 300, "SYN1"),
        (120, f1, behind_edge, 500, "SYN2"),
        (150, head, head_edge, 300, "SYN1"),
        (180, f1, behind_edge, 500, "SYN2"),
        (240, head, head_edge, 300, "SYN1"),
        (260, f1, behind_edge, 500, "SYN2"),
        (280, f2, behind_edge, 450, "SYN1"),
        (330, head, head_edge, 300, "SYN1"),
        (340, f2, behind_edge, 450, "SYN1"),
        (350, f1, behind_edge, 500, "SYN2"),
        (400, f2, behind_edge, 450, "SYN1"),
        (420, head, head_edge, 300, "SYN1"),
        (440, f1, behind_edge, 500, "SYN2"),
        (500, head, head_edge, 450, "SYN1"),
        (560, head, head_edge, 590, "SYN1"),
        (580, f1, behind_edge, 590, "SYN2"),
        (600, f2, behind_edge, 540, "SYN1"),
        (640, f1, head_edge, 150, "SYN2"),
        (660, f2, head_edge, 40, "SYN1"),
    ]
    for t, veh, edge, pos, line in pattern:
        rows.append(make_row(t=t + shift, t0=t0, veh=veh, edge=edge, pos_m=pos, line=line))
    return rows


def test_v15_part_of_window():
    t0 = t0_epoch()
    extra = {
        "SYN_E>SYN_A2": {"length_m": 600, "next": ["SYN_A2>SYN_D"], "from_name": "SYN_E_NAME", "to_name": "SYN_A_NAME"},
        "SYN_A2>SYN_D": {"length_m": 600, "next": [], "from_name": "SYN_A_NAME", "to_name": "SYN_D_NAME"},
        "SYN_F>SYN_A3": {"length_m": 600, "next": ["SYN_A3>SYN_G"], "from_name": "SYN_F_NAME", "to_name": "SYN_A_NAME"},
        "SYN_A3>SYN_G": {"length_m": 600, "next": [], "from_name": "SYN_A_NAME", "to_name": "SYN_G_NAME"},
    }
    names = {
        "SYN_E": "SYN_E_NAME",
        "SYN_A2": "SYN_A_NAME",
        "SYN_D": "SYN_D_NAME",
        "SYN_F": "SYN_F_NAME",
        "SYN_A3": "SYN_A_NAME",
        "SYN_G": "SYN_G_NAME",
    }
    graph = default_graph(extra, names)
    matcher = FakeMatcher(graph)
    # Owner O = V08
    fixes = _v08_pattern(t0, head="H", f1="F1", f2="F2", head_edge="SYN_A>SYN_B", behind_edge="SYN_Z>SYN_A")
    state, events = _run_timeline(fixes, t0, matcher, FakeStopTimes(), end_t=840)
    cleared = [e for e in events if e.get("type") == "cleared" and e.get("jam_key") == "SYN_A>SYN_B"]
    assert cleared
    C = cleared[0]["_t"]
    owner = next(j for j in state["jams"].values() if j["jam_key"] == "SYN_A>SYN_B")
    assert owner.get("owner") is True

    # Jam A at C+300.. (V08 up to 400 shifted) → fire C+540
    shift_a = C + 300
    fixes_a = _v08_pattern(
        t0,
        head="HA",
        f1="FA1",
        f2="FA2",
        head_edge="SYN_A2>SYN_D",
        behind_edge="SYN_E>SYN_A2",
        shift=shift_a,
    )
    # Keep head still after fire for a while
    for t in range(shift_a + 480, shift_a + 780 + 1, 80):
        fixes_a.append(make_row(t=t, t0=t0, veh="HA", edge="SYN_A2>SYN_D", pos_m=300, line="SYN1"))

    # Jam B: V04 + second follower, shift C+420 → fire C+660 with 2 queued
    shift_b = C + 420
    # F2 fresh fixes at the same times as F1 (detector.yaml V15).
    pattern_b = [
        (0, "HB", "SYN_A3>SYN_G", 300, "SYN1"),
        (60, "FB1", "SYN_F>SYN_A3", 500, "SYN2"),
        (60, "FB2", "SYN_F>SYN_A3", 450, "SYN1"),
        (80, "HB", "SYN_A3>SYN_G", 300, "SYN1"),
        (120, "FB1", "SYN_F>SYN_A3", 500, "SYN2"),
        (120, "FB2", "SYN_F>SYN_A3", 450, "SYN1"),
        (150, "HB", "SYN_A3>SYN_G", 300, "SYN1"),
        (180, "FB1", "SYN_F>SYN_A3", 500, "SYN2"),
        (180, "FB2", "SYN_F>SYN_A3", 450, "SYN1"),
        (240, "HB", "SYN_A3>SYN_G", 300, "SYN1"),
    ]
    fixes_b = [make_row(t=t + shift_b, t0=t0, veh=v, edge=e, pos_m=p, line=ln) for t, v, e, p, ln in pattern_b]

    all_fixes = fixes + fixes_a + fixes_b
    state2, events2 = _run_timeline(all_fixes, t0, FakeMatcher(graph), FakeStopTimes(), end_t=C + 700)

    jam_a = next(j for j in state2["jams"].values() if j["jam_key"] == "SYN_A2>SYN_D")
    jam_b = next(j for j in state2["jams"].values() if j["jam_key"] == "SYN_A3>SYN_G")
    # A attaches inside window (C+540)
    assert jam_a.get("part_of") == owner["jam_id"]
    assert jam_a.get("owner") is False
    # B at C+660 is outside window → new owner
    assert jam_b.get("part_of") is None
    assert jam_b.get("owner") is True
    assert jam_b.get("level") in ("major", "critical")


def test_v16_owner_restart_keeps_incident():
    t0 = t0_epoch()
    graph = default_graph()
    matcher = FakeMatcher(graph)
    # V08 + V09 reopen
    v08 = _v08_pattern(t0, head="H", f1="F1", f2="F2", head_edge="SYN_A>SYN_B", behind_edge="SYN_Z>SYN_A")
    v09 = [
        (900, "H2", "SYN_A>SYN_B", 300, "SYN2"),
        (960, "F3", "SYN_Z>SYN_A", 500, "SYN1"),
        (980, "H2", "SYN_A>SYN_B", 300, "SYN2"),
        (1020, "F3", "SYN_Z>SYN_A", 500, "SYN1"),
        (1050, "H2", "SYN_A>SYN_B", 300, "SYN2"),
        (1080, "F3", "SYN_Z>SYN_A", 500, "SYN1"),
        (1140, "H2", "SYN_A>SYN_B", 300, "SYN2"),
        (1160, "F3", "SYN_Z>SYN_A", 500, "SYN1"),
        (1220, "H2", "SYN_A>SYN_B", 450, "SYN2"),
        (1240, "F3", "SYN_Z>SYN_A", 500, "SYN1"),
        (1280, "H2", "SYN_A>SYN_B", 590, "SYN2"),
        (1300, "F3", "SYN_Z>SYN_A", 590, "SYN1"),
        (1360, "F3", "SYN_A>SYN_B", 150, "SYN1"),
    ]
    fixes = v08 + [make_row(t=t, t0=t0, veh=v, edge=e, pos_m=p, line=ln) for t, v, e, p, ln in v09]
    state, events = _run_timeline(fixes, t0, matcher, FakeStopTimes(), end_t=1540)
    reopen = _event_at(events, 1140, "incident", "SYN_A>SYN_B")
    assert reopen is not None and reopen.get("reopened") is True
    jam = next(j for j in state["jams"].values() if j["jam_key"] == "SYN_A>SYN_B")
    assert jam.get("owner") is True
    assert jam.get("part_of") is None
    first = _event_at(events, 240, "incident", "SYN_A>SYN_B")
    assert first["jam_id"] == reopen["jam_id"]
    # Second cleared in window
    cleared2 = [e for e in events if e.get("type") == "cleared" and e.get("_t", 0) >= 1480]
    assert cleared2
