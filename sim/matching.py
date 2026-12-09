"""Edge matcher (7.3 CORE). Rule: contracts/detector.yaml position_matching."""

from __future__ import annotations

import math
from typing import Any

# Row is monitor.types.Row (dict); avoid importing monitor to keep graph lane free of L4.

MATCH_RADIUS_M = 50.0


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _project_onto_polyline(
    lat: float, lon: float, geom: list[list[float]], length_m: float
) -> tuple[float, float] | None:
    """Return (pos_m along polyline, orthogonal distance_m), or None if geom unusable."""
    if len(geom) < 2 or length_m <= 0:
        return None

    best_dist = float("inf")
    best_pos = 0.0
    # Cumulative length along geom segments, then scale to length_m.
    seg_lens: list[float] = []
    raw_total = 0.0
    for i in range(len(geom) - 1):
        a_lat, a_lon = geom[i]
        b_lat, b_lon = geom[i + 1]
        sl = _haversine_m(a_lat, a_lon, b_lat, b_lon)
        seg_lens.append(sl)
        raw_total += sl
    scale = length_m / raw_total if raw_total > 0 else 1.0

    walked = 0.0
    for i, sl in enumerate(seg_lens):
        a_lat, a_lon = geom[i]
        b_lat, b_lon = geom[i + 1]
        # Project onto segment in local metres (equirectangular).
        lat0 = math.radians((a_lat + b_lat) / 2.0)
        mx = 6371000.0 * math.cos(lat0) * math.pi / 180.0
        my = 6371000.0 * math.pi / 180.0
        ax, ay = 0.0, 0.0
        bx = (b_lon - a_lon) * mx
        by = (b_lat - a_lat) * my
        px = (lon - a_lon) * mx
        py = (lat - a_lat) * my
        ab2 = bx * bx + by * by
        if ab2 <= 0:
            t = 0.0
            qx, qy = ax, ay
        else:
            t = max(0.0, min(1.0, (px * bx + py * by) / ab2))
            qx, qy = t * bx, t * by
        dist = math.hypot(px - qx, py - qy)
        pos = (walked + t * sl) * scale
        if dist < best_dist:
            best_dist = dist
            best_pos = pos
        walked += sl

    return best_pos, best_dist


class EdgeMatcher:
    def __init__(self, graph: dict, stop_times: Any) -> None:
        self._stop_times = stop_times
        self._edges: dict[str, dict] = {e["id"]: e for e in graph.get("edges", [])}
        # Per trip: ordered stop_ids and edge ids between consecutive stops.
        self._trip_stops: dict[str, list[str]] = {}
        self._trip_edges: dict[str, list[str]] = {}
        self._seq_to_edge: dict[str, dict[int, str]] = {}
        for tid in getattr(stop_times, "trip_ids", []) or []:
            stops = stop_times.trip_stops(tid)
            if len(stops) < 2:
                continue
            stop_ids = [s[1] for s in stops]
            edge_ids: list[str] = []
            seq_map: dict[int, str] = {}
            for i in range(len(stops) - 1):
                a_seq, a_id, _, _ = stops[i]
                b_id = stops[i + 1][1]
                eid = f"{a_id}>{b_id}"
                edge_ids.append(eid)
                seq_map[int(a_seq)] = eid
            self._trip_stops[tid] = stop_ids
            self._trip_edges[tid] = edge_ids
            self._seq_to_edge[tid] = seq_map

    def match(self, row: dict) -> tuple[str, float] | None:
        trip_id = row.get("trip_id")
        if not trip_id or not self._stop_times.in_gtfs(trip_id):
            return None
        first_dep = self._stop_times.first_departure_s(trip_id)
        if first_dep is None:
            return None

        # First departure already passed (relative to service-date midnight Prague).
        from datetime import datetime
        from zoneinfo import ZoneInfo

        prague = ZoneInfo("Europe/Prague")
        service_date = getattr(self._stop_times, "service_date", None)
        if service_date is None:
            return None
        midnight = datetime(
            service_date.year, service_date.month, service_date.day, tzinfo=prague
        )
        vehicle_ts = row.get("vehicle_ts")
        if vehicle_ts is None:
            vehicle_ts = row.get("snapshot_ts")
        if vehicle_ts is None:
            return None
        elapsed = int(vehicle_ts) - int(midnight.timestamp())
        if elapsed < first_dep:
            return None

        stops = self._trip_stops.get(trip_id)
        if not stops or len(stops) < 2:
            return None

        seq = row.get("current_stop_sequence")
        edge_id: str | None = None
        if seq is not None:
            try:
                seq_i = int(seq)
            except (TypeError, ValueError):
                seq_i = -1
            # Last stop of the trip => out of service.
            last_seq = self._stop_times.trip_stops(trip_id)[-1][0]
            if seq_i >= last_seq:
                return None
            edge_id = self._seq_to_edge.get(trip_id, {}).get(seq_i)

        lat = row.get("lat")
        lon = row.get("lon")
        if lat is None or lon is None:
            return None
        lat_f, lon_f = float(lat), float(lon)

        if edge_id is None:
            # Nearest edge of this trip's own stop pairs within 50 m.
            best: tuple[str, float, float] | None = None  # edge, pos_m, dist
            for eid in self._trip_edges.get(trip_id, ()):
                edge = self._edges.get(eid)
                if not edge:
                    continue
                proj = _project_onto_polyline(
                    lat_f, lon_f, edge.get("geom") or [], float(edge["length_m"])
                )
                if proj is None:
                    continue
                pos_m, dist_m = proj
                if dist_m > MATCH_RADIUS_M:
                    continue
                if best is None or dist_m < best[2]:
                    best = (eid, pos_m, dist_m)
            if best is None:
                return None
            return best[0], max(0.0, min(float(self._edges[best[0]]["length_m"]), best[1]))

        edge = self._edges.get(edge_id)
        if edge is None:
            return None
        proj = _project_onto_polyline(
            lat_f, lon_f, edge.get("geom") or [], float(edge["length_m"])
        )
        if proj is None:
            return None
        pos_m, dist_m = proj
        if dist_m > MATCH_RADIUS_M:
            return None
        length_m = float(edge["length_m"])
        return edge_id, max(0.0, min(length_m, pos_m))
