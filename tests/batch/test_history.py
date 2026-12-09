"""History index shape, gaps, area_name on marks, today door null."""

from __future__ import annotations

import gzip
import json
from datetime import date
from pathlib import Path

from monitor.history import (
    BinAccumulator,
    build_history_index,
    convert_gaps,
    merge_recording_gap,
    write_history_index,
)


def _row(jam_id: str, day: str, **kwargs):
    base = {
        "jam_id": jam_id,
        "jam_key": jam_id.split("@")[0],
        "edge": jam_id.split("@")[0],
        "day": day,
        "from_name": "Alpha",
        "to_name": "Beta",
        "t_start": "2026-12-02T10:00:00+01:00",
        "t_detect": "2026-12-02T10:04:00+01:00",
        "t_clear": "2026-12-02T10:20:00+01:00",
        "n_queued": 2,
        "lines": ["22"],
        "severity": "major",
        "severity_score": 12.0,
        "part_of": None,
        "kind": "replayed_detection",
        "area_name": "Alpha",
        "area": {"name": "Alpha", "jam_ids": [jam_id], "trams_n": 3, "lines": ["22"]},
    }
    base.update(kwargs)
    return base


def test_convert_gaps_to_prague():
    gaps = convert_gaps([{"from": "2026-12-02T06:48:59+00:00", "to": "2026-12-02T06:50:00+00:00"}])
    assert gaps[0]["from"].endswith("+01:00")
    assert "seconds" not in gaps[0]


def test_merge_recording_gap_adds_dns_hole():
    merged = merge_recording_gap([])
    assert len(merged) == 1
    assert merged[0]["from"].startswith("2026-12-07T22:40")
    # idempotent
    assert len(merge_recording_gap(merged)) == 1


def test_build_history_index_schema_and_today_door_null(tmp_path: Path):
    rows = [
        _row("UA>UB@20261202T090000Z", "2026-12-02"),
        _row(
            "UC>UD@20261202T100000Z",
            "2026-12-02",
            part_of="UA>UB@20261202T090000Z",
            severity="minor",
            severity_score=4.0,
            area=None,
            area_name=None,
        ),
    ]
    index = build_history_index(
        first_ts="2026-12-02T07:00:00+00:00",
        last_ts="2026-12-02T10:00:00+00:00",
        gaps=[{"from": "2026-12-02T08:00:00+00:00", "to": "2026-12-02T08:05:00+00:00"}],
        anomaly_rows=rows,
        bin_tram_counts=[10, 11, 12],
        bin_open_counts=[0, 1, 0],
        recorded_days=["2026-12-02"],
        today=date(2026, 12, 9),
    )
    assert index["v"] == 1
    assert index["detector_version"] == 1
    assert index["step_s"] == 300
    assert len(index["n"]) == len(index["open"]) == 3
    assert index["days"][-1] == {"day": "2026-12-09", "partial": False, "door": None}
    assert index["days"][0]["door"] == "UA>UB@20261202T090000Z"
    assert index["days"][0]["partial"] is True
    # every mark has never-null area_name; attached inherits owner area
    by_id = {m["jam_id"]: m for m in index["jams"]}
    assert by_id["UA>UB@20261202T090000Z"]["area_name"] == "Alpha"
    assert by_id["UC>UD@20261202T100000Z"]["area_name"] == "Alpha"
    assert "seconds" not in index["gaps"][0]

    path = write_history_index(index, tmp_path / "index.json.gz")
    with gzip.open(path, "rb") as fh:
        loaded = json.loads(fh.read().decode("utf-8"))
    assert loaded["jams"][0]["jam_id"] == "UA>UB@20261202T090000Z"


def test_bin_accumulator_counts_trams():
    bins = BinAccumulator("2026-12-02T08:00:00+00:00", "2026-12-02T08:20:00+00:00")
    # 08:00 UTC = 09:00 Prague
    bins.add_snapshot(1_796_198_400, ["service-0-1", "service-0-2"], open_jams=1)
    bins.add_snapshot(1_796_198_400 + 60, ["service-0-2", "service-0-3"], open_jams=0)
    t0, n, open_bins = bins.finalize()
    assert n[0] == 3
    assert open_bins[0] == 0  # last snapshot in bin wins for open
