"""Decode Golemio GTFS-RT pid_feed.pb into lake/positions rows + delays."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from google.transit import gtfs_realtime_pb2

from api.timeutil import UTC


def decode_pid_feed(
    raw: bytes, *, snapshot_ts: int
) -> tuple[list[dict[str, Any]], dict[str, int], int]:
    """Return (position rows, trip_id->delay_s, feed_header_ts)."""
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(raw)
    header_ts = int(feed.header.timestamp) if feed.header.timestamp else snapshot_ts

    delays: dict[str, int] = {}
    for ent in feed.entity:
        if not ent.HasField("trip_update"):
            continue
        tu = ent.trip_update
        trip_id = tu.trip.trip_id
        if not trip_id:
            continue
        delay = _trip_delay(tu)
        if delay is not None:
            delays[trip_id] = delay

    dt = datetime.fromtimestamp(snapshot_ts, tz=UTC).strftime("%Y-%m-%d")
    rows: list[dict[str, Any]] = []
    for ent in feed.entity:
        if not ent.HasField("vehicle"):
            continue
        v = ent.vehicle
        if not v.HasField("position"):
            continue
        vehicle_id = v.vehicle.id if v.HasField("vehicle") else ""
        if not vehicle_id:
            continue
        trip_id = v.trip.trip_id if v.HasField("trip") else None
        route_id = v.trip.route_id if v.HasField("trip") else None
        start_date = v.trip.start_date if v.HasField("trip") else None
        vehicle_ts = int(v.timestamp) if v.timestamp else snapshot_ts
        bearing = None
        if v.position.HasField("bearing"):
            bearing = float(v.position.bearing)
        speed = None
        if v.position.HasField("speed"):
            speed = float(v.position.speed)
        stop_seq = None
        if v.HasField("current_stop_sequence"):
            stop_seq = int(v.current_stop_sequence)
        rows.append(
            {
                "snapshot_ts": snapshot_ts,
                "vehicle_id": vehicle_id,
                "trip_id": trip_id or None,
                "route_id": route_id or None,
                "start_date": start_date or None,
                "lat": float(v.position.latitude),
                "lon": float(v.position.longitude),
                "bearing": bearing,
                "speed": speed,
                "current_stop_sequence": stop_seq,
                "vehicle_ts": vehicle_ts,
                "raw_file": "live",
                "dt": dt,
            }
        )
    return rows, delays, header_ts


def _trip_delay(tu: Any) -> int | None:
    """Latest observed delay for a trip: dep (else arr) of the highest stop_sequence."""
    best_seq = -1
    best: int | None = None
    for stu in tu.stop_time_update:
        seq = int(stu.stop_sequence) if stu.HasField("stop_sequence") else -1
        delay: int | None = None
        if stu.HasField("departure") and stu.departure.HasField("delay"):
            delay = int(stu.departure.delay)
        elif stu.HasField("arrival") and stu.arrival.HasField("delay"):
            delay = int(stu.arrival.delay)
        if delay is None:
            continue
        if seq >= best_seq:
            best_seq = seq
            best = delay
    return best


def rows_to_live_v(
    rows: list[dict[str, Any]], delays: dict[str, int]
) -> list[list[Any]]:
    """Build LiveFile.v rows; lat/lon rounded to 5 decimals."""
    out: list[list[Any]] = []
    for r in rows:
        trip_id = r.get("trip_id")
        delay_s = delays.get(trip_id) if trip_id else None
        out.append(
            [
                r["vehicle_id"],
                r.get("route_id"),
                trip_id,
                round(float(r["lat"]), 5),
                round(float(r["lon"]), 5),
                r.get("bearing"),
                delay_s,
                int(r["vehicle_ts"]),
            ]
        )
    return out


# keep timezone import referenced for type checkers
_ = timezone
