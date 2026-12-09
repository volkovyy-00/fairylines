"""GTFS stop times for one tram service date (7.2)."""

from __future__ import annotations

import csv
import io
import zipfile
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from ingest.lake import gtfs_zip_for

PRAGUE = ZoneInfo("Europe/Prague")

_DAY_NAMES = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)


def _parse_gtfs_time(value: str) -> int:
    """HH:MM:SS (may be >= 24:00) -> seconds after service-date midnight."""
    parts = value.strip().split(":")
    if len(parts) != 3:
        raise ValueError(f"bad GTFS time: {value!r}")
    h, m, s = (int(parts[0]), int(parts[1]), int(parts[2]))
    return h * 3600 + m * 60 + s


def _read_csv(zf: zipfile.ZipFile, name: str) -> list[dict[str, str]]:
    raw = zf.read(name).decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(raw)))


def active_service_ids(zf: zipfile.ZipFile, service_date: date) -> set[str]:
    ymd = service_date.strftime("%Y%m%d")
    dow = _DAY_NAMES[service_date.weekday()]
    active: set[str] = set()
    if "calendar.txt" in zf.namelist():
        for row in _read_csv(zf, "calendar.txt"):
            if row["start_date"] <= ymd <= row["end_date"] and row.get(dow) == "1":
                active.add(row["service_id"])
    if "calendar_dates.txt" in zf.namelist():
        for row in _read_csv(zf, "calendar_dates.txt"):
            if row["date"] != ymd:
                continue
            if row["exception_type"] == "1":
                active.add(row["service_id"])
            elif row["exception_type"] == "2":
                active.discard(row["service_id"])
    return active


def tram_route_ids(zf: zipfile.ZipFile) -> dict[str, str]:
    """route_id -> route_short_name for route_type 0 (tram)."""
    out: dict[str, str] = {}
    for row in _read_csv(zf, "routes.txt"):
        if row.get("route_type") == "0":
            short = row.get("route_short_name") or row["route_id"].lstrip("L")
            out[row["route_id"]] = short
    return out


class StopTimes:
    """Tram trips for one service date.

    Coordinator ruling (notes.md Decisions): expose `trip_ids` (list of trip ids
    for the service date). Contracts have no enumerator; L3 duck-types this.
    """

    def __init__(
        self,
        trips: dict[str, list[tuple[int, str, int, int]]],
        *,
        service_date: date,
    ) -> None:
        self._trips = trips
        self.service_date = service_date
        # Ruling: list attribute of trip ids for that service date.
        self.trip_ids: list[str] = sorted(trips.keys())

    def trip_stops(self, trip_id: str) -> list[tuple[int, str, int, int]]:
        return list(self._trips.get(trip_id, ()))

    def first_departure_s(self, trip_id: str) -> int | None:
        stops = self._trips.get(trip_id)
        if not stops:
            return None
        return stops[0][3]

    def in_gtfs(self, trip_id: str) -> bool:
        return trip_id in self._trips


_CACHE: dict[date, StopTimes] = {}


def load_stop_times(gtfs_zip: Path, service_date: date) -> StopTimes:
    with zipfile.ZipFile(gtfs_zip) as zf:
        routes = tram_route_ids(zf)
        services = active_service_ids(zf, service_date)
        trip_ids: set[str] = set()
        for row in _read_csv(zf, "trips.txt"):
            if row["route_id"] in routes and row["service_id"] in services:
                trip_ids.add(row["trip_id"])

        by_trip: dict[str, list[tuple[int, str, int, int]]] = {tid: [] for tid in trip_ids}
        for row in _read_csv(zf, "stop_times.txt"):
            tid = row["trip_id"]
            if tid not in by_trip:
                continue
            seq = int(row["stop_sequence"])
            stop_id = row["stop_id"]
            arr = _parse_gtfs_time(row["arrival_time"])
            dep = _parse_gtfs_time(row["departure_time"])
            by_trip[tid].append((seq, stop_id, arr, dep))

    for tid, stops in by_trip.items():
        stops.sort(key=lambda x: x[0])
    # Drop trips with no stop_times.
    by_trip = {tid: stops for tid, stops in by_trip.items() if stops}
    return StopTimes(by_trip, service_date=service_date)


def today_stop_times() -> StopTimes:
    """StopTimes of today's Prague service date, built once per date."""
    today = datetime.now(PRAGUE).date()
    cached = _CACHE.get(today)
    if cached is not None:
        return cached
    # Drop stale cache entries from previous dates.
    _CACHE.clear()
    st = load_stop_times(gtfs_zip_for(today), today)
    _CACHE[today] = st
    return st


def clear_today_cache() -> None:
    """Test helper: drop the today_stop_times cache."""
    _CACHE.clear()
