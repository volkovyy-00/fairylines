"""Chunk builder unit tests (no network)."""

from __future__ import annotations

from api.chunks import build_chunk_from_rows


def test_build_chunk_tram_deltas():
    day = "2026-12-02"
    hhmm = "0800"
    # step 0 at 08:00 Prague = 07:00 UTC in December
    # Use absolute epoch values consistent with floor
    from datetime import datetime
    from zoneinfo import ZoneInfo

    prague = ZoneInfo("Europe/Prague")
    start = datetime(2026, 12, 2, 8, 0, tzinfo=prague)
    start_ts = int(start.timestamp())

    def row(vid, lat, lon, ts):
        return {
            "vehicle_id": vid,
            "route_id": "L22",
            "trip_id": "22_1_1",
            "lat": lat,
            "lon": lon,
            "vehicle_ts": ts,
        }

    snaps = [
        (start_ts, [row("service-0-1", 50.0, 14.0, start_ts)]),
        (
            start_ts + 10,
            [row("service-0-1", 50.00001, 14.0, start_ts + 10)],
        ),
        (start_ts + 20, [row("service-0-1", 50.00001, 14.0, start_ts + 20)]),
    ]
    body = build_chunk_from_rows(day, hhmm, snaps)
    assert body["v"] == 1
    assert body["day"] == day
    assert body["step_s"] == 10
    assert len(body["d"]) == 29
    assert body["veh"][0][0] == "service-0-1"
    assert body["f0"][0] == [5_000_000, 1_400_000]
    # first delta step should carry dlat=1
    assert body["d"][0][0][0] == 0
    assert body["d"][0][0][1] == 1
    # unchanged position -> no row
    assert body["d"][1] == []
