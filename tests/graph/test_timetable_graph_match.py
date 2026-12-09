"""Golden tests for sim.timetable, sim.graph, sim.matching (7.2/7.3)."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from ingest.lake import gtfs_zip_for
from sim.graph import build_segment_graph, write_segment_graph
from sim.matching import EdgeMatcher
from sim.timetable import StopTimes, load_stop_times

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "samples"
SAMPLE_DAY = date(2026, 12, 2)
PRAGUE = ZoneInfo("Europe/Prague")


@pytest.fixture
def data_dir(monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("DATA_DIR", str(SAMPLES))
    return SAMPLES


@pytest.fixture
def gtfs_zip(data_dir: Path) -> Path:
    return gtfs_zip_for(SAMPLE_DAY)


@pytest.fixture
def stop_times(gtfs_zip: Path) -> StopTimes:
    return load_stop_times(gtfs_zip, SAMPLE_DAY)


@pytest.fixture
def graph(gtfs_zip: Path) -> dict:
    return build_segment_graph(gtfs_zip, SAMPLE_DAY)


def test_stop_times_trip_ids_enumerator(stop_times: StopTimes) -> None:
    """Coordinator ruling: StopTimes.trip_ids lists trip ids for the service date."""
    assert isinstance(stop_times.trip_ids, list)
    assert stop_times.trip_ids
    assert stop_times.trip_ids == sorted(stop_times.trip_ids)
    tid = stop_times.trip_ids[0]
    assert stop_times.in_gtfs(tid)
    stops = stop_times.trip_stops(tid)
    assert stops
    assert stops == sorted(stops, key=lambda x: x[0])
    assert stop_times.first_departure_s(tid) == stops[0][3]
    assert stop_times.first_departure_s("not-a-trip") is None
    assert stop_times.in_gtfs("not-a-trip") is False


def test_segment_graph_shape_and_schema(graph: dict) -> None:
    assert graph["service_date"] == SAMPLE_DAY.isoformat()
    assert graph["spacing_m"] == 35
    assert graph["edges"]
    assert graph["stops"]
    # Dec 2 public PID GTFS: hundreds of tram edges (688 measured for 9 Dec).
    assert 500 <= len(graph["edges"]) <= 1200

    edge = graph["edges"][0]
    for key in (
        "id",
        "from",
        "to",
        "from_name",
        "to_name",
        "length_m",
        "storage",
        "lines",
        "trams_per_h",
        "next",
        "geom",
    ):
        assert key in edge
    assert ">" in edge["id"]
    assert edge["length_m"] > 0
    assert edge["storage"] == max(1, int(edge["length_m"] // 35))
    assert len(edge["trams_per_h"]) == 24
    assert len(edge["geom"]) >= 2
    assert edge["geom"][0][0]  # lat first

    stop = graph["stops"][0]
    assert stop["area_key"].startswith("area:")
    # area_key uses the smallest stop id of the name group.
    by_name: dict[str, list[str]] = {}
    for s in graph["stops"]:
        by_name.setdefault(s["name"], []).append(s["id"])
    for name, ids in by_name.items():
        expected = f"area:{min(ids)}"
        for s in graph["stops"]:
            if s["name"] == name:
                assert s["area_key"] == expected


def test_shape_dist_unit_is_km_converted_to_metres(graph: dict) -> None:
    """7.2 acceptance: if max shape_dist < 100 the unit is km -> length_m in metres."""
    lengths = sorted(e["length_m"] for e in graph["edges"])
    # A few platform pairs can share near-identical shape_dist (floor 1 m); the
    # bulk must be real metres, not unscaled kilometres (~0.1–2).
    median = lengths[len(lengths) // 2]
    assert 100 < median < 1000
    assert max(lengths) < 5000
    metres_like = sum(1 for x in lengths if x >= 50)
    assert metres_like / len(lengths) > 0.9


def test_write_segment_graph(tmp_path: Path, graph: dict) -> None:
    path = write_segment_graph(graph, tmp_path / "segment_graph.json")
    assert path.is_file()
    text = path.read_text(encoding="utf-8")
    assert SAMPLE_DAY.isoformat() in text
    assert '"edges"' in text


def test_matcher_matches_mid_edge(graph: dict, stop_times: StopTimes) -> None:
    matcher = EdgeMatcher(graph, stop_times)
    # Pick a trip with at least 3 stops and an edge present in the graph.
    chosen = None
    for tid in stop_times.trip_ids:
        stops = stop_times.trip_stops(tid)
        if len(stops) < 3:
            continue
        seq, stop_a, _arr, dep = stops[1]
        stop_b = stops[2][1]
        edge_id = f"{stop_a}>{stop_b}"
        edge = next((e for e in graph["edges"] if e["id"] == edge_id), None)
        if edge is None or len(edge["geom"]) < 2:
            continue
        chosen = (tid, seq, edge, dep)
        break
    assert chosen is not None
    tid, seq, edge, dep = chosen
    # Midpoint of the edge geom.
    mid = edge["geom"][len(edge["geom"]) // 2]
    midnight = datetime(SAMPLE_DAY.year, SAMPLE_DAY.month, SAMPLE_DAY.day, tzinfo=PRAGUE)
    vehicle_ts = int(midnight.timestamp()) + dep + 60
    row = {
        "trip_id": tid,
        "current_stop_sequence": seq,
        "lat": mid[0],
        "lon": mid[1],
        "vehicle_ts": vehicle_ts,
        "snapshot_ts": vehicle_ts,
    }
    result = matcher.match(row)
    assert result is not None
    matched_edge, pos_m = result
    assert matched_edge == edge["id"]
    assert 0.0 <= pos_m <= edge["length_m"]


def test_matcher_rejects_before_first_departure(
    graph: dict, stop_times: StopTimes
) -> None:
    matcher = EdgeMatcher(graph, stop_times)
    tid = stop_times.trip_ids[0]
    stops = stop_times.trip_stops(tid)
    dep = stops[0][3]
    midnight = datetime(SAMPLE_DAY.year, SAMPLE_DAY.month, SAMPLE_DAY.day, tzinfo=PRAGUE)
    row = {
        "trip_id": tid,
        "current_stop_sequence": stops[0][0],
        "lat": graph["stops"][0]["lat"],
        "lon": graph["stops"][0]["lon"],
        "vehicle_ts": int(midnight.timestamp()) + dep - 120,
        "snapshot_ts": int(midnight.timestamp()) + dep - 120,
    }
    assert matcher.match(row) is None


def test_matcher_rejects_last_stop(graph: dict, stop_times: StopTimes) -> None:
    matcher = EdgeMatcher(graph, stop_times)
    tid = next(t for t in stop_times.trip_ids if len(stop_times.trip_stops(t)) >= 2)
    stops = stop_times.trip_stops(tid)
    last_seq = stops[-1][0]
    dep = stops[0][3]
    midnight = datetime(SAMPLE_DAY.year, SAMPLE_DAY.month, SAMPLE_DAY.day, tzinfo=PRAGUE)
    edge = graph["edges"][0]
    row = {
        "trip_id": tid,
        "current_stop_sequence": last_seq,
        "lat": edge["geom"][0][0],
        "lon": edge["geom"][0][1],
        "vehicle_ts": int(midnight.timestamp()) + dep + 60,
        "snapshot_ts": int(midnight.timestamp()) + dep + 60,
    }
    assert matcher.match(row) is None
