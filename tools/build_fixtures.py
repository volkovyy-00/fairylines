#!/usr/bin/env python3
"""Build small derived fixtures/ from samples/ (kickoff 3.2; components.md 7.1).

Tests read Parquet/GTFS from samples/ directly. fixtures/ holds only small
JSON/gz responses the mock and schema tests need. Sample jam values are
allowed here (preferences.md / kickoff 3.2).
"""

from __future__ import annotations

import gzip
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"
OUT = ROOT / "fixtures"

# Sample jam recorded in samples/ (owner expected id for that window).
JAM_ID = "U529Z1P>U1074Z2P@20261202T090121Z"
JAM_KEY = "U529Z1P>U1074Z2P"
DAY = "2026-12-02"
T_DETECT = "2026-12-02T10:01:21+01:00"
T_START = "2026-12-02T09:57:21+01:00"
T_CLEAR = "2026-12-02T10:18:00+01:00"
FROM_NAME = "Palmovka"
TO_NAME = "Krejcárek"
LAT, LON = 50.102474, 14.473387
# Palmovka alert first seen in sample hour (feed header time → Prague).
ALERT_ID = "alert-6158adb7-4a86-44d5-83f3-ebfec75bcf50"
ALERT_FIRST = "2026-12-02T10:12:44+01:00"  # 1796202364 UTC
ALERT_START = 1796201640
MEMBERS = ["service-0-9524", "service-0-8280", "service-0-9507"]
LINES = ["12", "31", "37"]


def write_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_gz_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with gzip.open(path, "wb") as f:
        f.write(raw)


def jam_file() -> dict:
    edge = JAM_KEY
    frames = []
    for plus, held in ((0, 2), (10, 4), (20, 5), (30, 3)):
        frames.append(
            {
                "plus_min": plus,
                "held": held,
                "edges": [edge] if plus > 0 else [edge],
                "lines": LINES[:2],
                "queue_m": float(35 * held),
            }
        )
    return {
        "jam_id": JAM_ID,
        "jam_key": JAM_KEY,
        "kind": "replayed_detection",
        "mode": "replay",
        "detector_version": 1,
        "from_name": FROM_NAME,
        "to_name": TO_NAME,
        "lat": LAT,
        "lon": LON,
        "t_start": T_START,
        "t_detect": T_DETECT,
        "t_clear": T_CLEAR,
        "severity": {"score": 8.5, "level": "major"},
        "part_of": None,
        "area": {
            "name": FROM_NAME,
            "jam_ids": [JAM_ID],
            "trams_n": 3,
            "lines": LINES,
        },
        "transitions": [
            {"ts": T_DETECT, "state": "INCIDENT", "signals": ["E1", "E2"]},
            {"ts": "2026-12-02T10:10:00+01:00", "state": "GROWING", "signals": ["E1", "E2"]},
            {"ts": "2026-12-02T10:15:00+01:00", "state": "CLEARING", "signals": ["E1", "E2"]},
            {"ts": T_CLEAR, "state": "CLEARED", "signals": ["E1", "E2"]},
        ],
        "observed": [
            {
                "ts": "2026-12-02T10:01:00+01:00",
                "n_queued": 2,
                "vehicles": MEMBERS,
                "lines": LINES,
            },
            {
                "ts": "2026-12-02T10:10:00+01:00",
                "n_queued": 2,
                "vehicles": MEMBERS,
                "lines": LINES,
            },
        ],
        "forecasts": [
            {
                "asof": T_DETECT,
                "delay_source": "timetable",
                "frames": frames,
            }
        ],
        "messages": [
            {
                "ts": T_DETECT,
                "type": "create",
                "title": f"{FROM_NAME} → {TO_NAME}",
                "body": "Replayed detection fixture.",
                "sent": False,
            }
        ],
        "official": {
            "alert_id": ALERT_ID,
            "first_seen": ALERT_FIRST,
            "alert_start": ALERT_START,
            "match": "stop",
            "outcome": "A",
            "lead_min": 11,
            "lead_s": 683,
        },
        "betterstack": None,
    }


def live_incidents() -> dict:
    return {
        "ts": "2026-12-02T10:05:00+01:00",
        "feed_ok": True,
        "detector_version": 1,
        "jams": [],
        "watch": [],
        "no_signal": [],
        "bus_stalled": [],
        "tram_flags": [],
    }


def anomalies_day() -> dict:
    return {
        "day": DAY,
        "partial": False,
        "jams": [
            {
                "jam_id": JAM_ID,
                "edge": JAM_KEY,
                "from_name": FROM_NAME,
                "to_name": TO_NAME,
                "t_start": T_START,
                "t_detect": T_DETECT,
                "t_clear": T_CLEAR,
                "n_queued": 2,
                "lines": LINES,
                "severity": "major",
                "severity_score": 8.5,
                "part_of": None,
                "kind": "replayed_detection",
                "area_name": FROM_NAME,
            }
        ],
        "door": JAM_ID,
        "gaps": [
            {
                "from": "2026-12-02T07:48:59+01:00",
                "to": "2026-12-02T07:50:00+01:00",
            }
        ],
    }


def history_index() -> dict:
    jam = anomalies_day()["jams"][0]
    return {
        "v": 1,
        "detector_version": 1,
        "first_ts": "2026-11-30T10:25:22+00:00",
        "last_ts": "2026-12-07T22:40:18+00:00",
        "t0": "2026-11-30T11:25:00+01:00",
        "step_s": 300,
        "n": [300, 310, 305],
        "open": [0, 1, 0],
        "gaps": [
            {"from": "2026-12-02T07:48:59+01:00", "to": "2026-12-02T07:50:00+01:00"},
            {"from": "2026-12-07T01:44:50+01:00", "to": "2026-12-07T01:47:00+01:00"},
        ],
        "jams": [jam],
        "days": [
            {"day": "2026-11-30", "partial": True, "door": None},
            {"day": DAY, "partial": False, "door": JAM_ID},
            {"day": "2026-12-09", "partial": False, "door": None},
        ],
    }


def topology() -> dict:
    tph = [0.0] * 24
    tph[17] = 12.0
    edge = {
        "id": JAM_KEY,
        "from": "U529Z1P",
        "to": "U1074Z2P",
        "from_name": FROM_NAME,
        "to_name": TO_NAME,
        "length_m": 980.0,
        "storage": 28,
        "lines": ["12", "24", "3"],
        "trams_per_h": tph,
        "next": [],
        "geom": [[LAT, LON], [50.094761, 14.474228]],
    }
    # A second busy edge so presets can resolve to real edge keys.
    karlovo = {
        "id": "U1040Z1P>U1045Z1P",
        "from": "U1040Z1P",
        "to": "U1045Z1P",
        "from_name": "Karlovo náměstí",
        "to_name": "Moráň",
        "length_m": 420.0,
        "storage": 12,
        "lines": ["2", "3", "10", "16", "22"],
        "trams_per_h": [0.0] * 17 + [34.0] + [0.0] * 6,
        "next": [],
        "geom": [[50.0755, 14.4180], [50.0740, 14.4165]],
    }
    cechuv = {
        "id": "U1000Z1P>U1001Z1P",
        "from": "U1000Z1P",
        "to": "U1001Z1P",
        "from_name": "Čechův most",
        "to_name": "Malostranská",
        "length_m": 350.0,
        "storage": 10,
        "lines": ["15"],
        "trams_per_h": [0.0] * 17 + [7.0] + [0.0] * 6,
        "next": [],
        "geom": [[50.0930, 14.4130], [50.0910, 14.4080]],
    }
    stops = [
        {
            "id": "U529Z1P",
            "name": FROM_NAME,
            "area_key": "area:U529Z1P",
            "lat": LAT,
            "lon": LON,
        },
        {
            "id": "U1074Z2P",
            "name": TO_NAME,
            "area_key": "area:U1074Z2P",
            "lat": 50.094761,
            "lon": 14.474228,
        },
        {
            "id": "U1040Z1P",
            "name": "Karlovo náměstí",
            "area_key": "area:U1040Z1P",
            "lat": 50.0755,
            "lon": 14.4180,
        },
        {
            "id": "U1045Z1P",
            "name": "Moráň",
            "area_key": "area:U1045Z1P",
            "lat": 50.0740,
            "lon": 14.4165,
        },
        {
            "id": "U1000Z1P",
            "name": "Čechův most",
            "area_key": "area:U1000Z1P",
            "lat": 50.0930,
            "lon": 14.4130,
        },
        {
            "id": "U1001Z1P",
            "name": "Malostranská",
            "area_key": "area:U1001Z1P",
            "lat": 50.0910,
            "lon": 14.4080,
        },
    ]
    return {
        "service_date": DAY,
        "spacing_m": 35,
        "edges": [edge, karlovo, cechuv],
        "stops": stops,
    }


def presets() -> dict:
    # openapi PresetList: {service_date, presets: Preset[]}
    return {
        "service_date": DAY,
        "presets": [
            {
                "id": "trunk-karlovo-moran",
                "label": "Karlovo nám. to Moráň",
                "target_kind": "edge",
                "target": "U1040Z1P>U1045Z1P",
                "minutes": 30,
                "trams_per_h": 34,
                "lines_n": 5,
            },
            {
                "id": "single-cechuv-malostranska",
                "label": "Čechův most to Malostranská",
                "target_kind": "edge",
                "target": "U1000Z1P>U1001Z1P",
                "minutes": 30,
                "trams_per_h": 7,
                "lines_n": 1,
            },
        ],
    }


def closure() -> dict:
    target = "U1040Z1P>U1045Z1P"
    frames = []
    for m in range(61):
        held = 0 if m == 0 or m > 30 else max(1, 8 - m // 5)
        edges = [[target, held]] if held else []
        frames.append(
            {
                "m": m,
                "held": held,
                "edges": edges,
                "lines": ["22"] if held else [],
                "queue_m": float(held * 35),
            }
        )
    return {
        "t": "20261202T1000",
        "target": target,
        "target_kind": "edge",
        "block_min": 30,
        "modelled": True,
        "delay_source": "timetable",
        "blocked_edges": [target],
        "frames": frames,
        "null_check": {"added_delay_min": 0},
    }


def live_file() -> dict:
    return {
        "ts": "2026-12-02T10:05:00+01:00",
        "mode": "REPLAY",
        "fields": [
            "vehicle_id",
            "route_id",
            "trip_id",
            "lat",
            "lon",
            "bearing",
            "delay_s",
            "fix_ts",
        ],
        "v": [
            [
                "service-0-9524",
                "L12",
                "12_21679_261019",
                LAT,
                LON,
                180.0,
                90,
                1796202300,
            ],
            [
                "service-0-8280",
                "L31",
                "31_1176_260914",
                50.103566,
                14.473715,
                175.0,
                120,
                1796202305,
            ],
        ],
    }


def chunk(day: str, hhmm: str, start_iso: str) -> dict:
    return {
        "v": 1,
        "day": day,
        "start": start_iso,
        "step_s": 10,
        "veh": [
            ["service-0-9524", "L12", "12_21679_261019"],
            ["service-0-8280", "L31", "31_1176_260914"],
        ],
        "f0": [[5010247, 1447339], [5010357, 1447371]],
        "d": [[[0, 1, 0], [1, 0, 1]]] + [[] for _ in range(28)],
    }


def stats() -> dict:
    return {
        "snapshots": 63057,
        "positions": 33460208,
        "stop_updates": 357852500,
        "trips": 337099,
        "days": 8,
        "jams": 1,
        "lead": {"median_min": 11, "n_with_alert": 1, "n_jams": 1},
        "jams_per_day": [{"day": DAY, "all": 1, "owners": 1}],
        "jams_per_day_max": 1,
        "first_ts": "2026-11-30T10:25:22+00:00",
        "last_ts": "2026-12-07T22:40:18+00:00",
        "build": "idle",
        "detector_version": 1,
        "feed_ok": True,
        "featured_jam_id": JAM_ID,
        "betterstack": {
            "autopost": False,
            "dry_run": True,
            "paused": False,
            "open_n": 0,
            "breaker_tripped": False,
        },
    }


def meta() -> dict:
    return {
        "sample_day": DAY,
        "sample_jam_id": JAM_ID,
        "sample_hours_utc": ["07", "08", "09", "10"],
        "samples_root": "samples/",
        "notes": (
            "Parquet and GTFS stay in samples/; fixtures/ holds small derived "
            "API bodies for mocks and schema tests (kickoff 3.2)."
        ),
    }


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    write_json(OUT / "meta.json", meta())
    write_json(OUT / "api" / "topology.json", topology())
    write_json(OUT / "api" / "presets.json", presets())
    write_json(OUT / "api" / "incidents_live.json", live_incidents())
    write_json(OUT / "api" / "stats.json", stats())
    write_json(OUT / "api" / "anomalies_day.json", anomalies_day())
    write_json(OUT / "api" / "closure.json", closure())
    write_json(OUT / "jams" / f"{JAM_ID}.json", jam_file())
    write_gz_json(OUT / "live" / "latest.json.gz", live_file())
    write_gz_json(OUT / "history" / "index.json.gz", history_index())
    write_gz_json(
        OUT / "chunks" / "v1" / DAY / "1000.json.gz",
        chunk(DAY, "1000", "2026-12-02T10:00:00+01:00"),
    )
    write_gz_json(
        OUT / "chunks" / "v1" / DAY / "1005.json.gz",
        chunk(DAY, "1005", "2026-12-02T10:05:00+01:00"),
    )

    # One raw .pb.gz from the sample window (small).
    src_pb = next((SAMPLES / "raw").rglob("*.pb.gz"))
    dest_pb = OUT / "raw" / src_pb.name
    dest_pb.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_pb, dest_pb)

    # Pointer file for GTFS (do not duplicate the zip).
    write_json(
        OUT / "gtfs.json",
        {"path": "samples/gtfs/PID_GTFS_2026-12-02.zip", "service_date": DAY},
    )

    (OUT / "README.md").write_text(
        "# fixtures/\n\n"
        "Small derived files for mocks and schema tests. Lake Parquet and GTFS "
        "stay under `samples/` (kickoff 3.2). Rebuild with "
        "`python tools/build_fixtures.py`.\n",
        encoding="utf-8",
    )
    print(f"wrote fixtures under {OUT}")


if __name__ == "__main__":
    main()
