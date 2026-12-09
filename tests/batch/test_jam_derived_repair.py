"""Stop-name fill + observed repair for incomplete replay jam files (P1-B)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

FEATURED = "U272Z1P>U529Z1P@20261202T090400Z"
JAM_KEY = "U272Z1P>U529Z1P"


def _graph() -> dict[str, Any]:
    return {
        "service_date": "2026-12-02",
        "spacing_m": 35,
        "edges": [
            {
                "id": JAM_KEY,
                "from": "U272Z1P",
                "to": "U529Z1P",
                "from_name": "Divadlo pod Palmovkou",
                "to_name": "Palmovka",
                "length_m": 350,
                "storage": 10,
                "lines": ["3", "24", "30"],
                "trams_per_h": [0] * 24,
                "next": [],
                "geom": [[50.1, 14.4], [50.1, 14.47]],
            }
        ],
        "stops": [
            {
                "id": "U272Z1P",
                "name": "Divadlo pod Palmovkou",
                "area_key": "area:U272Z1P",
                "lat": 50.1,
                "lon": 14.47,
            },
            {
                "id": "U529Z1P",
                "name": "Palmovka",
                "area_key": "area:U529Z1P",
                "lat": 50.1,
                "lon": 14.47,
            },
        ],
    }


@pytest.fixture
def data_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    root = tmp_path / "data"
    (root / "derived" / "jams").mkdir(parents=True)
    monkeypatch.setenv("DATA_DIR", str(root))
    return root


def test_fill_jam_stop_names_replaces_stop_codes():
    from monitor.batch import fill_jam_stop_names

    jam = {"jam_key": JAM_KEY, "from_name": "U272Z1P", "to_name": "U529Z1P"}
    assert fill_jam_stop_names(jam, _graph()) is True
    assert jam["from_name"] == "Divadlo pod Palmovkou"
    assert jam["to_name"] == "Palmovka"
    # second pass is a no-op
    assert fill_jam_stop_names(jam, _graph()) is False


def test_fill_jam_stop_names_from_stops_when_edge_missing():
    from monitor.batch import fill_jam_stop_names

    graph = {
        "service_date": "2026-12-02",
        "spacing_m": 35,
        "edges": [],
        "stops": _graph()["stops"],
    }
    jam = {"jam_key": JAM_KEY, "from_name": "U272Z1P", "to_name": "U529Z1P"}
    assert fill_jam_stop_names(jam, graph) is True
    assert jam["from_name"] == "Divadlo pod Palmovkou"
    assert jam["to_name"] == "Palmovka"


def test_repair_jam_derived_fills_names_and_observed(data_env: Path, monkeypatch: pytest.MonkeyPatch):
    from monitor import batch

    body = {
        "jam_id": FEATURED,
        "jam_key": JAM_KEY,
        "kind": "replayed_detection",
        "mode": "replay",
        "detector_version": 1,
        "from_name": "U272Z1P",
        "to_name": "U529Z1P",
        "lat": 50.1,
        "lon": 14.47,
        "t_start": "2026-12-02T10:04:00+01:00",
        "t_detect": "2026-12-02T10:04:00+01:00",
        "t_clear": "2026-12-02T10:36:51+01:00",
        "severity": {"score": 149.5, "level": "critical"},
        "part_of": None,
        "area": {"name": "U272Z1P", "jam_ids": [FEATURED], "trams_n": 2, "lines": ["3", "24"]},
        "transitions": [{"ts": "2026-12-02T10:04:00+01:00", "state": "INCIDENT", "signals": ["E1", "E2"]}],
        "observed": [],
        "forecasts": [{"asof": "2026-12-02T10:04:00+01:00", "delay_source": "timetable", "frames": []}],
        "messages": [{"ts": "x", "type": "create", "title": "keep", "body": "keep", "sent": False}],
        "official": {"outcome": "R", "match": "line", "alert_id": "a1"},
        "betterstack": None,
    }
    path = data_env / "derived" / "jams" / f"{FEATURED}.json"
    path.write_text(json.dumps(body), encoding="utf-8")

    (data_env / "derived" / "segment_graph.json").write_text(json.dumps(_graph()), encoding="utf-8")

    observed = [
        {
            "ts": "2026-12-02T10:04:00+01:00",
            "n_queued": 3,
            "vehicles": ["service-0-a", "service-0-b", "service-0-c", "service-0-d"],
            "lines": ["3", "24", "30"],
        }
    ]

    def fake_observed_from_recording(day, jam_key, *, t_start_epoch, t_clear_epoch):
        assert day == date(2026, 12, 2)
        assert jam_key == JAM_KEY
        assert t_start_epoch is not None
        return observed

    monkeypatch.setattr(batch, "_observed_from_recording", fake_observed_from_recording)

    assert batch.repair_jam_derived(FEATURED) is True
    patched = json.loads(path.read_text(encoding="utf-8"))
    assert patched["jam_id"] == FEATURED
    assert patched["from_name"] == "Divadlo pod Palmovkou"
    assert patched["to_name"] == "Palmovka"
    assert patched["observed"] == observed
    assert patched["area"]["name"] == "Divadlo pod Palmovkou"
    # preserved
    assert patched["mode"] == "replay"
    assert patched["official"] == body["official"]
    assert patched["betterstack"] is None
    assert patched["forecasts"] == body["forecasts"]
    assert patched["messages"] == body["messages"]
    assert patched["kind"] == "replayed_detection"


def test_repair_skips_protected_and_live(data_env: Path, monkeypatch: pytest.MonkeyPatch):
    from monitor import batch

    live_id = "U1Z1P>U2Z1P@20261202T090400Z"
    live_path = data_env / "derived" / "jams" / f"{live_id}.json"
    live_path.write_text(
        json.dumps(
            {
                "jam_id": live_id,
                "jam_key": "U1Z1P>U2Z1P",
                "mode": "live",
                "from_name": "U1Z1P",
                "to_name": "U2Z1P",
                "observed": [],
                "betterstack": None,
            }
        ),
        encoding="utf-8",
    )
    (data_env / "derived" / "segment_graph.json").write_text(json.dumps(_graph()), encoding="utf-8")
    assert batch.repair_jam_derived(live_id) is False
    assert json.loads(live_path.read_text())["mode"] == "live"

    posted = FEATURED
    (data_env / "derived" / "incidents.json").write_text(
        json.dumps({posted: {"state": "resolved", "incident_id": "x"}}),
        encoding="utf-8",
    )
    posted_path = data_env / "derived" / "jams" / f"{posted}.json"
    posted_path.write_text(
        json.dumps(
            {
                "jam_id": posted,
                "jam_key": JAM_KEY,
                "mode": "replay",
                "from_name": "U272Z1P",
                "to_name": "U529Z1P",
                "observed": [],
                "marker": "keep",
            }
        ),
        encoding="utf-8",
    )
    assert batch.repair_jam_derived(posted) is False
    assert json.loads(posted_path.read_text())["marker"] == "keep"


def test_run_batch_repair_pass_when_days_already_done(data_env: Path, monkeypatch: pytest.MonkeyPatch):
    """Even with all days _done, run_batch still repairs incomplete jam files."""
    from monitor import batch

    done = data_env / "derived" / "jams" / "_done" / "2026-12-02"
    done.parent.mkdir(parents=True, exist_ok=True)
    done.write_text("1", encoding="utf-8")

    path = data_env / "derived" / "jams" / f"{FEATURED}.json"
    path.write_text(
        json.dumps(
            {
                "jam_id": FEATURED,
                "jam_key": JAM_KEY,
                "mode": "replay",
                "kind": "replayed_detection",
                "from_name": "U272Z1P",
                "to_name": "U529Z1P",
                "observed": [],
                "area": {"name": "U272Z1P", "jam_ids": [FEATURED], "trams_n": 1, "lines": ["3"]},
                "official": {"outcome": "R"},
                "betterstack": None,
                "forecasts": [],
                "messages": [],
                "transitions": [],
                "severity": {"score": 1, "level": "minor"},
                "t_start": "2026-12-02T10:04:00+01:00",
                "t_detect": "2026-12-02T10:04:00+01:00",
                "t_clear": None,
                "lat": 0,
                "lon": 0,
                "part_of": None,
            }
        ),
        encoding="utf-8",
    )
    (data_env / "derived" / "segment_graph.json").write_text(json.dumps(_graph()), encoding="utf-8")
    # minimal anomalies so stats/history can run
    import pyarrow as pa
    import pyarrow.parquet as pq

    table = pa.table(
        {
            "jam_id": [FEATURED],
            "jam_key": [JAM_KEY],
            "day": ["2026-12-02"],
            "from_name": ["U272Z1P"],
            "to_name": ["U529Z1P"],
            "area_name": ["U272Z1P"],
            "lat": [50.1],
            "lon": [14.47],
            "t_start": ["2026-12-02T10:04:00+01:00"],
            "t_detect": ["2026-12-02T10:04:00+01:00"],
            "t_clear": [None],
            "n_queued": [1],
            "lines": [["3"]],
            "severity_score": [1.0],
            "severity": ["minor"],
            "part_of": [None],
            "kind": ["replayed_detection"],
            "mode": ["replay"],
            "official_alert_id": [None],
            "alert_first_seen": [None],
            "lead_outcome": ["R"],
            "evidence": [[]],
        }
    )
    pq.write_table(table, data_env / "derived" / "anomalies.parquet")

    import sys
    import types

    lake = types.ModuleType("ingest.lake")
    lake.read_manifest = lambda: {
        "first_ts": "2026-12-02T07:00:00+00:00",
        "last_ts": "2026-12-02T10:00:00+00:00",
        "gaps": [],
        "snapshots": 10,
        "days": 1,
    }
    lake.stats = lambda: {}
    monkeypatch.setitem(sys.modules, "ingest.lake", lake)
    ingest = types.ModuleType("ingest")
    ingest.lake = lake
    monkeypatch.setitem(sys.modules, "ingest", ingest)

    monkeypatch.setattr(batch, "_today_prague", lambda: date(2026, 12, 9))
    monkeypatch.setattr(batch, "load_alerts", lambda day=None: [])
    monkeypatch.setattr(
        batch,
        "_observed_from_recording",
        lambda day, jam_key, *, t_start_epoch, t_clear_epoch: [
            {
                "ts": "2026-12-02T10:04:00+01:00",
                "n_queued": 2,
                "vehicles": ["service-0-1", "service-0-2", "service-0-3"],
                "lines": ["3", "24"],
            }
        ],
    )

    result = batch.run_batch(["2026-12-02"])
    assert result["days"] == 0
    assert result["repaired"] == 1
    patched = json.loads(path.read_text(encoding="utf-8"))
    assert patched["from_name"] == "Divadlo pod Palmovkou"
    assert patched["to_name"] == "Palmovka"
    assert patched["observed"]
    assert patched["betterstack"] is None
    assert patched["official"] == {"outcome": "R"}
    assert patched["mode"] == "replay"


def test_append_observed_minute_once_per_prague_minute():
    from monitor.batch import _append_observed_minute

    jam: dict[str, Any] = {"observed": [], "n_queued": 1, "lines": ["22"], "members": ["a", "b"]}
    rec = {"state": "INCIDENT", "n_queued": 2, "lines": ["22"], "members": ["a", "b", "c"]}
    # same Prague minute
    _append_observed_minute(jam, snapshot_ts=1_796_201_040, rec=rec)  # 2026-12-02 10:04:00+01
    _append_observed_minute(jam, snapshot_ts=1_796_201_050, rec=rec)  # +10s same minute
    assert len(jam["observed"]) == 1
    assert jam["observed"][0]["vehicles"] == ["a", "b", "c"]
    assert jam["observed"][0]["n_queued"] == 2
    # next minute
    _append_observed_minute(jam, snapshot_ts=1_796_201_100, rec=rec)
    assert len(jam["observed"]) == 2
