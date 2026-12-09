"""Closure helpers: target expansion, 61-frame response shape, errors."""

from __future__ import annotations

import json

import pytest

from sim.engine import (
    ClosureError,
    _closure_frame,
    added_delay_min,
    expand_target,
    snowdrift,
)
from tests.sim.conftest import T0_MARK


def _closure_like(
    graph: dict,
    trips: object,
    t: str,
    target: str,
    minutes: int,
    t0: int,
    delays: dict | None = None,
) -> dict:
    """Build a ClosureResponse without today_graph/today_stop_times (L2)."""
    kind, blocked = expand_target(graph, target)
    delay_map = dict(delays or {})
    frames_raw = snowdrift(graph, trips, delay_map, blocked, t0, minutes)
    null_delay = added_delay_min(graph, trips, delay_map, [], t0, minutes)
    return {
        "t": t,
        "target": target,
        "target_kind": kind,
        "block_min": minutes,
        "modelled": True,
        "delay_source": "live" if delay_map else "timetable",
        "blocked_edges": blocked,
        "frames": [_closure_frame(fr) for fr in frames_raw],
        "null_check": {"added_delay_min": float(null_delay)},
    }


def test_closure_61_frames_under_three_seconds(busy_graph, busy_trips, t0_epoch) -> None:
    import time

    t0 = time.perf_counter()
    body = _closure_like(
        busy_graph,
        busy_trips,
        T0_MARK,
        "U237Z1P>U237Z4P",
        30,
        t0_epoch,
    )
    elapsed = time.perf_counter() - t0
    assert len(body["frames"]) == 61
    assert body["frames"][0]["m"] == 0
    assert body["frames"][-1]["m"] == 60
    assert body["null_check"]["added_delay_min"] == 0.0
    assert body["modelled"] is True
    assert body["blocked_edges"] == ["U237Z1P>U237Z4P"]
    # ClosureFrame edges are pairs.
    for fr in body["frames"]:
        for pair in fr["edges"]:
            assert len(pair) == 2
            assert isinstance(pair[0], str)
            assert isinstance(pair[1], int)
            assert pair[1] >= 1
    assert elapsed < 3.0, f"closure took {elapsed:.3f}s"


def test_closure_stop_area_null_check(busy_graph, busy_trips, t0_epoch) -> None:
    body = _closure_like(
        busy_graph,
        busy_trips,
        T0_MARK,
        "area:U237Z1P",
        20,
        t0_epoch,
    )
    assert body["target_kind"] == "stop_area"
    assert body["null_check"]["added_delay_min"] == 0.0
    assert "U237Z1P>U237Z4P" in body["blocked_edges"]
    assert "U237Z2P>U500Z1P" in body["blocked_edges"]


def test_closure_bad_minutes_via_public_api(monkeypatch, busy_graph, busy_trips) -> None:
    import sys
    import types

    import sim.engine as eng

    graph_mod = types.ModuleType("sim.graph")
    graph_mod.today_graph = lambda: busy_graph  # type: ignore[attr-defined]
    tt_mod = types.ModuleType("sim.timetable")
    tt_mod.today_stop_times = lambda: busy_trips  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "sim.graph", graph_mod)
    monkeypatch.setitem(sys.modules, "sim.timetable", tt_mod)

    with pytest.raises(ClosureError) as ei:
        eng.closure(T0_MARK, "U237Z1P>U237Z4P", 15, delays={})
    assert ei.value.code == "bad_minutes"


def test_plain_stop_id_unknown(busy_graph) -> None:
    with pytest.raises(ClosureError) as ei:
        expand_target(busy_graph, "U237Z1P")
    assert ei.value.code == "unknown_target"


def test_unknown_area_key(busy_graph) -> None:
    with pytest.raises(ClosureError) as ei:
        expand_target(busy_graph, "area:U237Z2P")  # not the smallest id of the area
    assert ei.value.code == "unknown_target"


def test_unknown_edge(busy_graph) -> None:
    with pytest.raises(ClosureError) as ei:
        expand_target(busy_graph, "U1>U2")
    assert ei.value.code == "unknown_target"


def test_repeat_closure_identical(busy_graph, busy_trips, t0_epoch) -> None:
    a = _closure_like(busy_graph, busy_trips, T0_MARK, "U237Z1P>U237Z4P", 30, t0_epoch)
    b = _closure_like(busy_graph, busy_trips, T0_MARK, "U237Z1P>U237Z4P", 30, t0_epoch)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_trunk_holds_more_than_single_line(busy_graph, busy_trips, t0_epoch) -> None:
    trunk = snowdrift(
        busy_graph, busy_trips, {}, ["U237Z1P>U237Z4P"], t0_epoch, 30
    )
    single = snowdrift(
        busy_graph, busy_trips, {}, ["U68Z1P>U360Z1P"], t0_epoch, 30
    )
    max_trunk = max(fr["held"] for fr in trunk)
    max_single = max(fr["held"] for fr in single)
    assert max_trunk > max_single
