"""run_batch orchestration with mocked lake + detector (no network)."""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from monitor.version import DETECTOR_VERSION

PRAGUE = ZoneInfo("Europe/Prague")


def _iso(epoch: int) -> str:
    return datetime.fromtimestamp(epoch, tz=PRAGUE).isoformat(timespec="seconds")


class FakeStopTimes:
    def trip_stops(self, trip_id: str):
        return []

    def first_departure_s(self, trip_id: str):
        return None

    def in_gtfs(self, trip_id: str) -> bool:
        return True


class FakeMatcher:
    def __init__(self, graph=None, stop_times=None):
        self.graph = graph
        self.stop_times = stop_times

    def match(self, row):
        return ("U1Z1P>U2Z1P", 10.0)


def _fake_step_factory(jam_id: str = "U1Z1P>U2Z1P@20261202T090400Z"):
    """Emit one jam on the third snapshot, clear on the last."""

    def step(state: dict, rows: list, ctx) -> tuple[dict, list]:
        state = dict(state or {})
        jams = dict(state.get("jams") or {})
        events: list[dict[str, Any]] = []
        ts = ctx.snapshot_ts
        # gap_before must not crash; clocks would reset in real detector
        if ctx.gap_before:
            state["gap_seen"] = True

        ticks = state.setdefault("_ticks", 0)
        state["_ticks"] = ticks + 1

        if ticks == 2 and jam_id not in jams:
            jams[jam_id] = {
                "jam_key": "U1Z1P>U2Z1P",
                "from_name": "Alpha",
                "to_name": "Beta",
                "lat": 50.1,
                "lon": 14.4,
                "t_start": _iso(ts - 240),
                "t_detect": _iso(ts),
                "t_start_epoch": ts - 240,
                "t_detect_epoch": ts,
                "t_clear": None,
                "cleared_ts": None,
                "n_queued": 2,
                "lines": ["22"],
                "level": "major",
                "score": 12.0,
                "part_of": None,
                "owner": True,
                "members": ["service-0-1", "service-0-2", "service-0-3"],
                "transitions": [{"ts": _iso(ts), "state": "INCIDENT", "signals": ["E1", "E2"]}],
                "observed": [
                    {
                        "ts": _iso(ts),
                        "n_queued": 2,
                        "vehicles": ["service-0-1", "service-0-2", "service-0-3"],
                        "lines": ["22"],
                    }
                ],
                "state": "INCIDENT",
            }
            events.append(
                {
                    "seq": 1,
                    "ts": _iso(ts),
                    "type": "jam",
                    "data": {
                        "type": "incident",
                        "jam_id": jam_id,
                        "jam_key": "U1Z1P>U2Z1P",
                        "level": "major",
                        "n_queued": 2,
                        "lines": ["22"],
                        "signals": ["E1", "E2"],
                        "reopened": False,
                        "snapshot_ts": ts,
                        "owner": True,
                        "from_name": "Alpha",
                        "to_name": "Beta",
                        "t_start_epoch": ts - 240,
                    },
                }
            )
        elif jam_id in jams and ticks >= 5 and jams[jam_id].get("cleared_ts") is None:
            jams[jam_id] = dict(jams[jam_id])
            jams[jam_id]["t_clear"] = _iso(ts)
            jams[jam_id]["cleared_ts"] = ts
            jams[jam_id]["state"] = "CLEARED"
            events.append(
                {
                    "seq": 2,
                    "ts": _iso(ts),
                    "type": "jam",
                    "data": {
                        "type": "cleared",
                        "jam_id": jam_id,
                        "jam_key": "U1Z1P>U2Z1P",
                        "level": "major",
                        "n_queued": 0,
                        "lines": ["22"],
                        "signals": [],
                        "snapshot_ts": ts,
                    },
                }
            )

        state["jams"] = jams
        state["snapshot_ts"] = ts
        return state, events

    return step


@pytest.fixture
def data_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    root = tmp_path / "data"
    (root / "derived" / "jams").mkdir(parents=True)
    (root / "lake" / "alerts").mkdir(parents=True)
    monkeypatch.setenv("DATA_DIR", str(root))
    return root


def _install_fakes(monkeypatch: pytest.MonkeyPatch, snaps: list[dict], jam_id: str):
    import sys
    import types

    lake = types.ModuleType("ingest.lake")

    def iter_day(day: date):
        for s in snaps:
            yield s

    def gaps_for_day(day: date):
        return []

    def read_manifest():
        return {
            "first_ts": "2026-12-02T07:00:00+00:00",
            "last_ts": "2026-12-02T10:00:00+00:00",
            "gaps": [
                {
                    "from": "2026-12-02T06:48:59+00:00",
                    "to": "2026-12-02T06:50:00+00:00",
                    "seconds": 61,
                }
            ],
            "snapshots": 100,
            "days": 1,
        }

    def gtfs_zip_for(day: date):
        return Path("/tmp/fake-gtfs.zip")

    def stats():
        return {}

    lake.iter_day = iter_day
    lake.gaps_for_day = gaps_for_day
    lake.read_manifest = read_manifest
    lake.gtfs_zip_for = gtfs_zip_for
    lake.stats = stats

    ingest_mod = types.ModuleType("ingest")
    ingest_mod.lake = lake
    monkeypatch.setitem(sys.modules, "ingest", ingest_mod)
    monkeypatch.setitem(sys.modules, "ingest.lake", lake)

    sim = types.ModuleType("sim")

    def build_segment_graph(z, d):
        return {
            "service_date": d.isoformat(),
            "spacing_m": 35,
            "edges": [
                {
                    "id": "U1Z1P>U2Z1P",
                    "from": "U1Z1P",
                    "to": "U2Z1P",
                    "from_name": "Alpha",
                    "to_name": "Beta",
                    "length_m": 100,
                    "storage": 2,
                    "lines": ["22"],
                    "trams_per_h": [0] * 24,
                    "next": [],
                    "geom": [[50.0, 14.0], [50.1, 14.1]],
                }
            ],
            "stops": [],
        }

    def load_stop_times(z, d):
        return FakeStopTimes()

    def jam_forecast(jam_key, t_detect, graph, trips, delays):
        return [
            {"plus_min": 0, "held": 1, "edges": [jam_key], "lines": ["22"], "queue_m": 35},
            {"plus_min": 10, "held": 2, "edges": [jam_key], "lines": ["22"], "queue_m": 70},
            {"plus_min": 20, "held": 3, "edges": [jam_key], "lines": ["22"], "queue_m": 105},
            {"plus_min": 30, "held": 4, "edges": [jam_key], "lines": ["22"], "queue_m": 140},
        ]

    sim.build_segment_graph = build_segment_graph
    sim.load_stop_times = load_stop_times
    sim.EdgeMatcher = FakeMatcher
    sim.jam_forecast = jam_forecast
    monkeypatch.setitem(sys.modules, "sim", sim)

    det = types.ModuleType("monitor.detector")
    det.step = _fake_step_factory(jam_id)
    monkeypatch.setitem(sys.modules, "monitor.detector", det)


def _snapshots(base: int = 1_796_198_400) -> list[dict]:
    # six snapshots 10s apart; second has gap_before
    out = []
    for i in range(6):
        out.append(
            {
                "snapshot_ts": base + i * 10,
                "gap_before": i == 1,
                "rows": [
                    {
                        "snapshot_ts": base + i * 10,
                        "vehicle_id": "service-0-1",
                        "trip_id": "22_1",
                        "route_id": "L22",
                        "start_date": "20261202",
                        "lat": 50.1,
                        "lon": 14.4,
                        "bearing": 90.0,
                        "speed": None,
                        "current_stop_sequence": 3,
                        "vehicle_ts": base + i * 10 - 5,
                        "dt": "2026-12-02",
                    }
                ],
            }
        )
    return out


def test_run_batch_writes_outputs_and_featured(data_env: Path, monkeypatch: pytest.MonkeyPatch):
    jam_id = "U1Z1P>U2Z1P@20261202T090400Z"
    _install_fakes(monkeypatch, _snapshots(), jam_id)

    # freeze "today" after the sample day
    monkeypatch.setattr("monitor.batch._today_prague", lambda: date(2026, 12, 9))

    from monitor.batch import run_batch

    result = run_batch(["2026-12-02", "2026-12-09"])  # today skipped
    assert result["days"] == 1
    assert result["jams"] == 1
    assert result["owners"] == 1

    jam_path = data_env / "derived" / "jams" / f"{jam_id}.json"
    body = json.loads(jam_path.read_text(encoding="utf-8"))
    assert body["kind"] == "replayed_detection"
    assert body["mode"] == "replay"
    assert body["detector_version"] == DETECTOR_VERSION
    assert body["official"]["outcome"] in ("A", "B", "R", "C", "D")
    assert body["messages"][0]["sent"] is False
    assert body["area"] is not None
    assert body["area"]["name"] == "Alpha"
    assert body["forecasts"]  # featured gets forecast
    assert body["forecasts"][0]["delay_source"] == "timetable"

    done = (data_env / "derived" / "jams" / "_done" / "2026-12-02").read_text().strip()
    assert done == str(DETECTOR_VERSION)

    demo = json.loads((data_env / "derived" / "demo_candidates.json").read_text())
    assert demo[0]["jam_id"] == jam_id  # featured = detector pick, never pinned

    stats = json.loads((data_env / "derived" / "stats.json").read_text())
    assert stats["lead"]["n_jams"] == 1
    assert "jams_per_day_max" in stats

    assert (data_env / "derived" / "anomalies.parquet").is_file()
    assert (data_env / "derived" / "history" / "index.json.gz").is_file()

    # second run skips _done day
    result2 = run_batch(["2026-12-02"])
    assert result2["days"] == 0


def test_run_batch_leaves_live_and_posted_untouched(data_env: Path, monkeypatch: pytest.MonkeyPatch):
    jam_id = "U1Z1P>U2Z1P@20261202T090400Z"
    _install_fakes(monkeypatch, _snapshots(), jam_id)
    monkeypatch.setattr("monitor.batch._today_prague", lambda: date(2026, 12, 9))

    live_body = {
        "jam_id": jam_id,
        "jam_key": "U1Z1P>U2Z1P",
        "kind": None,
        "mode": "live",
        "detector_version": 1,
        "from_name": "Alpha",
        "to_name": "Beta",
        "lat": 0,
        "lon": 0,
        "t_start": _iso(1),
        "t_detect": _iso(1),
        "t_clear": None,
        "severity": {"score": 1, "level": "major"},
        "part_of": None,
        "area": None,
        "transitions": [],
        "observed": [],
        "forecasts": [],
        "messages": [],
        "official": None,
        "betterstack": None,
    }
    jam_path = data_env / "derived" / "jams" / f"{jam_id}.json"
    jam_path.write_text(json.dumps(live_body), encoding="utf-8")

    from monitor.batch import run_batch

    run_batch(["2026-12-02"])
    kept = json.loads(jam_path.read_text(encoding="utf-8"))
    assert kept["mode"] == "live"
    assert kept["official"] is None


def test_run_batch_respects_incidents_json(data_env: Path, monkeypatch: pytest.MonkeyPatch):
    jam_id = "U1Z1P>U2Z1P@20261202T090400Z"
    _install_fakes(monkeypatch, _snapshots(), jam_id)
    monkeypatch.setattr("monitor.batch._today_prague", lambda: date(2026, 12, 9))

    (data_env / "derived" / "incidents.json").write_text(
        json.dumps(
            {
                jam_id: {
                    "state": "open",
                    "mode": "live",
                    "incident_id": "real-id",
                    "created_at": "x",
                    "resolved_at": None,
                    "responses": [],
                    "last_error": None,
                }
            }
        ),
        encoding="utf-8",
    )
    # seed a posted-looking file
    seed = {
        "jam_id": jam_id,
        "mode": "replay",
        "kind": "betterstack",
        "official": {"outcome": "C", "alert_id": None, "first_seen": None, "alert_start": None, "match": None, "lead_min": None, "lead_s": None},
        "marker": "do-not-touch",
    }
    path = data_env / "derived" / "jams" / f"{jam_id}.json"
    path.write_text(json.dumps(seed), encoding="utf-8")

    from monitor.batch import run_batch

    run_batch(["2026-12-02"])
    kept = json.loads(path.read_text(encoding="utf-8"))
    assert kept.get("marker") == "do-not-touch"
