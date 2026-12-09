"""Monitor test fixtures: synthetic matcher/stop_times for detector.yaml vectors."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from monitor.health import get_detector_config, set_detector_config_override

PRAGUE = timezone(timedelta(hours=1))
REPO = Path(__file__).resolve().parents[2]
DETECTOR_YAML = REPO / "contracts" / "detector.yaml"


@pytest.fixture(autouse=True)
def _clear_config_override():
    set_detector_config_override(None)
    yield
    set_detector_config_override(None)


@pytest.fixture(scope="session")
def detector_cfg() -> dict:
    with DETECTOR_YAML.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


@pytest.fixture(scope="session")
def vectors(detector_cfg) -> list[dict]:
    return list(detector_cfg["test_vectors"]["vectors"])


class FakeStopTimes:
    def __init__(self, trip_stops: dict[str, list] | None = None):
        self._stops = trip_stops or {}

    def trip_stops(self, trip_id: str):
        if trip_id in self._stops:
            return list(self._stops[trip_id])
        # Long synthetic trip so default current_stop_sequence=5 is mid-trip (not G3).
        return [(i, f"SYN_S{i}", i * 60, i * 60) for i in range(1, 21)]

    def first_departure_s(self, trip_id: str):
        stops = self.trip_stops(trip_id)
        return int(stops[0][3]) if stops else None

    def in_gtfs(self, trip_id: str) -> bool:
        return True


class FakeMatcher:
    def __init__(self, graph: dict, overrides: dict[str, tuple[str, float]] | None = None):
        self.graph = graph
        self.overrides = overrides or {}
        # row key by vehicle for last match from test runner
        self._by_fix: dict[tuple[str, int], tuple[str, float]] = {}

    def set_fix(self, vehicle_id: str, vehicle_ts: int, edge: str, pos_m: float) -> None:
        self._by_fix[(vehicle_id, vehicle_ts)] = (edge, pos_m)

    def match(self, row: dict):
        vid = row["vehicle_id"]
        vts = int(row["vehicle_ts"])
        key = (vid, vts)
        if key in self._by_fix:
            return self._by_fix[key]
        if "edge" in row and "pos_m" in row:
            return (row["edge"], float(row["pos_m"]))
        return None


def default_graph(extra_edges: dict | None = None, extra_names: dict | None = None) -> dict:
    edges = {
        "SYN_Z>SYN_A": {"length_m": 600, "next": ["SYN_A>SYN_B"], "from_name": "SYN_Z_NAME", "to_name": "SYN_A_NAME"},
        "SYN_A>SYN_B": {"length_m": 600, "next": ["SYN_B>SYN_C"], "from_name": "SYN_A_NAME", "to_name": "SYN_B_NAME"},
        "SYN_B>SYN_C": {"length_m": 600, "next": [], "from_name": "SYN_B_NAME", "to_name": "SYN_C_NAME"},
    }
    stop_names = {
        "SYN_Z": "SYN_Z_NAME",
        "SYN_A": "SYN_A_NAME",
        "SYN_B": "SYN_B_NAME",
        "SYN_C": "SYN_C_NAME",
    }
    if extra_edges:
        for eid, e in extra_edges.items():
            a, _, b = eid.partition(">")
            edges[eid] = {
                "length_m": float(e.get("length_m", 600)),
                "next": list(e.get("next") or []),
                "from_name": e.get("from_name"),
                "to_name": e.get("to_name"),
            }
        if extra_names:
            stop_names.update(extra_names)
            for eid, e in edges.items():
                a, _, b = eid.partition(">")
                if not e.get("from_name"):
                    e["from_name"] = stop_names.get(a, a)
                if not e.get("to_name"):
                    e["to_name"] = stop_names.get(b, b)
    return {"edges": edges, "stop_names": stop_names}


def t0_epoch(local_hhmm: str = "12:00", day: str = "2026-12-09") -> int:
    h, m = map(int, local_hhmm.split(":"))
    y, mo, d = map(int, day.split("-"))
    return int(datetime(y, mo, d, h, m, 0, tzinfo=PRAGUE).timestamp())


def veh_id(label: str, kind: str = "tram") -> str:
    if kind == "bus":
        return f"service-3-{label}"
    if kind == "trolleybus":
        return f"service-11-{label}"
    return f"service-0-{label}"


def make_row(
    *,
    t: int,
    t0: int,
    veh: str,
    edge: str,
    pos_m: float,
    line: str = "SYN1",
    kind: str = "tram",
    current_stop_sequence: int = 5,
    at_last_stop: bool = False,
    scheduled_departure_ts: int | None = None,
    trip_id: str | None = None,
) -> dict:
    snapshot_ts = t0 + t
    # Place vehicles along a fake line so same pos_m => same lat/lon.
    # 1 metre ≈ 1e-5 deg lat.
    base_lat = 50.0
    base_lon = 14.0
    # Encode edge into lon offset so different edges differ.
    edge_hash = sum(ord(c) for c in edge) % 1000
    lat = base_lat + pos_m * 1e-5
    lon = base_lon + edge_hash * 1e-4
    return {
        "snapshot_ts": snapshot_ts,
        "vehicle_id": veh_id(veh, kind),
        "trip_id": trip_id or f"SYN_{veh}_TRIP",
        "route_id": f"L{line}" if not line.startswith("L") else line,
        "line": line,
        "lat": lat,
        "lon": lon,
        "bearing": 0.0,
        "speed": None,
        "current_stop_sequence": current_stop_sequence,
        "vehicle_ts": snapshot_ts,
        "edge": edge,
        "pos_m": pos_m,
        "at_last_stop": at_last_stop,
        "scheduled_departure_ts": scheduled_departure_ts,
        "dt": "2026-12-09",
    }
