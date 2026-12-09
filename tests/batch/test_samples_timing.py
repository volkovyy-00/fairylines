"""Time batch-shaped work over samples/ (I/O + lead; full step needs L2/L4).

Reports seconds per recorded hour for the coordinator (~12:05 CET target).
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import pyarrow.parquet as pq
import pytest

SAMPLES = Path(__file__).resolve().parents[2] / "samples"
HOURS = 4  # samples cover UTC 07–10 on 2026-12-02


@pytest.mark.skipif(not (SAMPLES / "lake" / "positions").is_dir(), reason="samples/lake missing")
def test_samples_batch_seconds_per_hour(capsys):
    """Walk sample positions + alerts the way the batch pass will; print s/hour."""
    t0 = time.perf_counter()

    pos_files = sorted((SAMPLES / "lake" / "positions").rglob("*.parquet"))
    assert pos_files, "expected sample position parquet files"

    n_rows = 0
    n_snaps = 0
    prev_ts = None
    gaps = 0
    gap_threshold_s = 60
    for f in pos_files:
        table = pq.read_table(f, columns=["snapshot_ts", "vehicle_id"])
        snaps = table.column("snapshot_ts").to_pylist()
        vids = table.column("vehicle_id").to_pylist()
        n_rows += table.num_rows
        # group by snapshot_ts (ordered in file)
        cur = None
        for ts, vid in zip(snaps, vids):
            ts = int(ts)
            if ts != cur:
                n_snaps += 1
                if prev_ts is not None and ts - prev_ts > gap_threshold_s:
                    gaps += 1
                prev_ts = ts
                cur = ts
            _ = vid  # tram filter would run here

    alert_rows = 0
    for f in sorted((SAMPLES / "lake" / "alerts").rglob("*.parquet")):
        alert_rows += pq.read_table(f).num_rows

    # lead matching cost on real alerts (synthetic jam)
    from monitor.batch import compute_official

    alerts = []
    for f in sorted((SAMPLES / "lake" / "alerts").rglob("*.parquet")):
        table = pq.read_table(f)
        for i in range(table.num_rows):
            alerts.append({col: table.column(col)[i].as_py() for col in table.column_names})

    # use a stop name that appears in headers if any; else outcome C/R path still runs
    jam = {
        "jam_key": "U529Z1P>U1074Z2P",
        "from_name": "Palmovka",
        "to_name": "Krejcárek",
        "t_start_epoch": 1_796_201_000,
        "t_detect_epoch": 1_796_201_240,
        "lines": ["3", "8", "10"],
        "stop_ids": ["U529Z1P", "U1074Z2P"],
    }
    for _ in range(10):
        compute_official(
            jam,
            alerts=alerts,
            gaps=[],
            first_ts_epoch=1_796_190_000,
            t_clear_epoch=1_796_202_000,
        )

    elapsed = time.perf_counter() - t0
    s_per_hour = elapsed / HOURS
    # Note: this is I/O + lead only until L2 iter_day + L4 step land.
    print(
        f"SAMPLES_BATCH_IO lead+scan: {elapsed:.3f}s over {HOURS}h "
        f"=> {s_per_hour:.3f}s/hour | rows={n_rows} snaps={n_snaps} "
        f"gap_holes={gaps} alerts={alert_rows} "
        f"(full step/batch pending L2+L4)"
    )
    assert elapsed > 0
    assert n_snaps > 0
