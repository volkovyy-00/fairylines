"""Golden tests for ingest.lake (7.2 CORE + kickoff 3.12 gaps)."""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from ingest import lake

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "samples"
PRAGUE = ZoneInfo("Europe/Prague")
SAMPLE_DAY = date(2026, 12, 2)


@pytest.fixture
def data_dir(monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("DATA_DIR", str(SAMPLES))
    return SAMPLES


def test_stats_match_manifest(data_dir: Path) -> None:
    manifest = lake.read_manifest()
    s = lake.stats()
    assert s["snapshots"] == manifest["snapshots"]
    assert s["positions"] == manifest["positions"]
    assert s["stop_updates"] == manifest["stop_updates"]
    assert s["trips"] == manifest["trips"]
    assert s["days"] == manifest["days"]
    assert s["first_ts"] == manifest["first_ts"]
    assert s["last_ts"] == manifest["last_ts"]


def test_gtfs_zip_for_timetable_rule(data_dir: Path) -> None:
    path = lake.gtfs_zip_for(SAMPLE_DAY)
    assert path.name.startswith("PID_GTFS_")
    assert path.is_file()
    assert path == SAMPLES / "gtfs" / "PID_GTFS_2026-12-02.zip"


def test_iter_day_ordered_and_prague_day(data_dir: Path) -> None:
    prev = -1
    n = 0
    for snap in lake.iter_day(SAMPLE_DAY):
        assert snap["snapshot_ts"] > prev
        prev = snap["snapshot_ts"]
        assert isinstance(snap["gap_before"], bool)
        assert snap["rows"]
        # All rows belong to the Prague calendar day.
        for row in snap["rows"][:3]:
            local = datetime.fromtimestamp(row["snapshot_ts"], tz=PRAGUE).date()
            assert local == SAMPLE_DAY
        n += 1
        if n >= 50:
            break
    assert n >= 50


def test_iter_day_never_out_of_order(data_dir: Path) -> None:
    stamps = [s["snapshot_ts"] for s in lake.iter_day(SAMPLE_DAY)]
    assert stamps == sorted(stamps)
    assert stamps == sorted(set(stamps))


def _write_positions(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.table(
        {
            "snapshot_ts": pa.array([r["snapshot_ts"] for r in rows], type=pa.int64()),
            "vehicle_id": [r["vehicle_id"] for r in rows],
            "trip_id": [r.get("trip_id") for r in rows],
            "route_id": [r.get("route_id") for r in rows],
            "start_date": [r.get("start_date") for r in rows],
            "lat": [r["lat"] for r in rows],
            "lon": [r["lon"] for r in rows],
            "bearing": [r.get("bearing") for r in rows],
            "speed": [r.get("speed") for r in rows],
            "current_stop_sequence": [r.get("current_stop_sequence") for r in rows],
            "vehicle_ts": pa.array([r["vehicle_ts"] for r in rows], type=pa.int64()),
            "raw_file": [r.get("raw_file", "x") for r in rows],
            "dt": [r["dt"] for r in rows],
        }
    )
    pq.write_table(table, path)


def test_gap_before_and_gaps_for_day_from_snapshot_holes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Kickoff 3.12: consecutive snapshot_ts > gap_threshold_s => gap_before + gaps_for_day."""
    day = date(2026, 12, 9)
    # Prague 12:00 and 12:02 (+120 s) with threshold 60.
    t0 = int(datetime(2026, 12, 9, 12, 0, 0, tzinfo=PRAGUE).timestamp())
    t1 = t0 + 10
    t2 = t0 + 120  # hole of 110 s between t1 and t2
    rows = []
    for ts in (t0, t1, t2):
        rows.append(
            {
                "snapshot_ts": ts,
                "vehicle_id": "service-0-1",
                "trip_id": "x",
                "route_id": "L1",
                "start_date": "20261209",
                "lat": 50.0,
                "lon": 14.0,
                "bearing": None,
                "speed": None,
                "current_stop_sequence": 1,
                "vehicle_ts": ts,
                "raw_file": "r",
                "dt": "2026-12-09",
            }
        )
    lake_root = tmp_path / "lake"
    _write_positions(lake_root / "positions" / "dt=2026-12-09" / "h=11.parquet", rows)
    manifest = {
        "snapshots": 3,
        "positions": 3,
        "stop_updates": 0,
        "trips": 0,
        "days": 1,
        "first_ts": "2026-12-09T11:00:00+00:00",
        "last_ts": "2026-12-09T11:02:00+00:00",
        "gap_threshold_s": 60,
        "gaps": [],  # hole missing from manifest must still be detected
    }
    (lake_root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))

    snaps = list(lake.iter_day(day))
    assert [s["snapshot_ts"] for s in snaps] == [t0, t1, t2]
    assert snaps[0]["gap_before"] is False
    assert snaps[1]["gap_before"] is False
    assert snaps[2]["gap_before"] is True

    gaps = lake.gaps_for_day(day)
    assert len(gaps) == 1
    assert gaps[0]["seconds"] == 110
    assert gaps[0]["from"].endswith("+01:00")
    assert gaps[0]["to"].endswith("+01:00")
