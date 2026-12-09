"""Segment graph builder (7.3 CORE — graph only)."""

from __future__ import annotations

import json
import math
import os
import zipfile
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from ingest.lake import gtfs_zip_for
from ingest.paths import derived_dir
from sim.timetable import _parse_gtfs_time, _read_csv, active_service_ids, tram_route_ids

PRAGUE = ZoneInfo("Europe/Prague")
SPACING_M = 35.0


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _shape_scale(max_dist: float) -> float:
    """Acceptance: if max shape_dist_traveled < 100 the unit is km."""
    return 1000.0 if max_dist < 100.0 else 1.0


def _slice_geom(
    shape_pts: list[tuple[float, float, float]],
    d0: float,
    d1: float,
    scale: float,
    fallback: list[list[float]],
) -> list[list[float]]:
    """Polyline [lat, lon] between shape distances d0..d1 (raw GTFS units)."""
    if not shape_pts or d1 <= d0:
        return fallback
    lo, hi = min(d0, d1), max(d0, d1)
    pts: list[list[float]] = []
    for i, (lat, lon, dist) in enumerate(shape_pts):
        if dist < lo:
            continue
        if dist > hi:
            if i > 0 and (not pts or pts[-1] != [shape_pts[i - 1][0], shape_pts[i - 1][1]]):
                # include the previous point if we jumped past hi
                plat, plon, _ = shape_pts[i - 1]
                if not pts:
                    pts.append([plat, plon])
            break
        pts.append([lat, lon])
    if len(pts) < 2:
        return fallback
    return pts


def build_segment_graph(gtfs_zip: Path, service_date: date) -> dict:
    """SegmentGraph dict of derived.json; returns a dict, writes nothing."""
    with zipfile.ZipFile(gtfs_zip) as zf:
        routes = tram_route_ids(zf)
        services = active_service_ids(zf, service_date)
        trips: dict[str, dict] = {}
        for row in _read_csv(zf, "trips.txt"):
            if row["route_id"] in routes and row["service_id"] in services:
                trips[row["trip_id"]] = {
                    "route_id": row["route_id"],
                    "shape_id": row.get("shape_id") or "",
                    "line": routes[row["route_id"]],
                }

        stops_all = {
            row["stop_id"]: row
            for row in _read_csv(zf, "stops.txt")
            if row.get("location_type", "0") in ("", "0")
        }

        tram_shape_ids = {t["shape_id"] for t in trips.values() if t["shape_id"]}
        shapes: dict[str, list[tuple[float, float, float]]] = defaultdict(list)
        max_shape_dist = 0.0
        if "shapes.txt" in zf.namelist():
            for row in _read_csv(zf, "shapes.txt"):
                # Tram shapes only: whole-feed max can exceed 100 while still km (metro).
                if row["shape_id"] not in tram_shape_ids:
                    continue
                dist = float(row["shape_dist_traveled"] or 0.0)
                if dist > max_shape_dist:
                    max_shape_dist = dist
                shapes[row["shape_id"]].append(
                    (float(row["shape_pt_lat"]), float(row["shape_pt_lon"]), dist)
                )
            for sid in shapes:
                shapes[sid].sort(key=lambda p: p[2])

        stop_times: dict[str, list[dict]] = defaultdict(list)
        max_st_dist = 0.0
        for row in _read_csv(zf, "stop_times.txt"):
            tid = row["trip_id"]
            if tid not in trips:
                continue
            dist = float(row["shape_dist_traveled"] or 0.0)
            if dist > max_st_dist:
                max_st_dist = dist
            stop_times[tid].append(row)

        # Unit check (7.2 acceptance): if max < 100 the unit is km (tram trips only).
        scale = _shape_scale(max(max_shape_dist, max_st_dist))

        # Edge accumulators.
        length_samples: dict[str, list[float]] = defaultdict(list)
        lines: dict[str, set[str]] = defaultdict(set)
        hours: dict[str, list[int]] = defaultdict(lambda: [0] * 24)
        next_edges: dict[str, set[str]] = defaultdict(set)
        geom_src: dict[str, tuple[str, float, float]] = {}
        endpoints: dict[str, tuple[str, str]] = {}
        used_stops: set[str] = set()

        for tid, rows in stop_times.items():
            rows.sort(key=lambda r: int(r["stop_sequence"]))
            trip = trips[tid]
            line = trip["line"]
            shape_id = trip["shape_id"]
            for i in range(len(rows) - 1):
                a, b = rows[i], rows[i + 1]
                a_id, b_id = a["stop_id"], b["stop_id"]
                edge_id = f"{a_id}>{b_id}"
                endpoints[edge_id] = (a_id, b_id)
                used_stops.add(a_id)
                used_stops.add(b_id)
                lines[edge_id].add(line)
                da = float(a["shape_dist_traveled"] or 0.0)
                db = float(b["shape_dist_traveled"] or 0.0)
                delta = (db - da) * scale
                if delta > 0:
                    length_samples[edge_id].append(delta)
                dep_s = _parse_gtfs_time(a["departure_time"])
                hours[edge_id][(dep_s // 3600) % 24] += 1
                if edge_id not in geom_src and shape_id:
                    geom_src[edge_id] = (shape_id, da, db)
                if i + 2 < len(rows):
                    c_id = rows[i + 2]["stop_id"]
                    next_edges[edge_id].add(f"{b_id}>{c_id}")

        edges_out: list[dict] = []
        for edge_id, (from_id, to_id) in sorted(endpoints.items()):
            sa = stops_all.get(from_id)
            sb = stops_all.get(to_id)
            from_name = sa["stop_name"] if sa else from_id
            to_name = sb["stop_name"] if sb else to_id
            samples = length_samples.get(edge_id) or []
            if samples:
                samples_sorted = sorted(samples)
                length_m = samples_sorted[len(samples_sorted) // 2]
            else:
                if sa and sb:
                    length_m = _haversine_m(
                        float(sa["stop_lat"]),
                        float(sa["stop_lon"]),
                        float(sb["stop_lat"]),
                        float(sb["stop_lon"]),
                    )
                else:
                    length_m = SPACING_M
            length_m = max(length_m, 1.0)
            storage = max(1, int(math.floor(length_m / SPACING_M)))

            fallback_geom: list[list[float]] = []
            if sa and sb:
                fallback_geom = [
                    [float(sa["stop_lat"]), float(sa["stop_lon"])],
                    [float(sb["stop_lat"]), float(sb["stop_lon"])],
                ]
            geom = fallback_geom
            src = geom_src.get(edge_id)
            if src:
                sid, d0, d1 = src
                geom = _slice_geom(shapes.get(sid, []), d0, d1, scale, fallback_geom)

            edges_out.append(
                {
                    "id": edge_id,
                    "from": from_id,
                    "to": to_id,
                    "from_name": from_name,
                    "to_name": to_name,
                    "length_m": float(length_m),
                    "storage": storage,
                    "lines": sorted(lines[edge_id]),
                    "trams_per_h": list(hours[edge_id]),
                    "next": sorted(next_edges.get(edge_id, ())),
                    "geom": geom,
                }
            )

        # Stop areas: tram platforms that share stop_name; area_key = area:{min id}.
        name_to_ids: dict[str, list[str]] = defaultdict(list)
        for sid in used_stops:
            row = stops_all.get(sid)
            if not row:
                continue
            name_to_ids[row["stop_name"]].append(sid)
        area_key_for: dict[str, str] = {}
        for _name, ids in name_to_ids.items():
            key = f"area:{min(ids)}"
            for sid in ids:
                area_key_for[sid] = key

        stops_out: list[dict] = []
        for sid in sorted(used_stops):
            row = stops_all.get(sid)
            if not row:
                continue
            stops_out.append(
                {
                    "id": sid,
                    "name": row["stop_name"],
                    "area_key": area_key_for[sid],
                    "lat": float(row["stop_lat"]),
                    "lon": float(row["stop_lon"]),
                }
            )

    return {
        "service_date": service_date.isoformat(),
        "spacing_m": SPACING_M,
        "edges": edges_out,
        "stops": stops_out,
    }


def write_segment_graph(graph: dict, path: Path | None = None) -> Path:
    if path is None:
        path = derived_dir() / "segment_graph.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(graph, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)
    return path


_GRAPH_CACHE: dict[date, dict] = {}


def today_graph() -> dict:
    """SegmentGraph of today's Prague service date, built once per date."""
    today = datetime.now(PRAGUE).date()
    cached = _GRAPH_CACHE.get(today)
    if cached is not None:
        return cached
    _GRAPH_CACHE.clear()
    g = build_segment_graph(gtfs_zip_for(today), today)
    _GRAPH_CACHE[today] = g
    return g


def clear_today_graph_cache() -> None:
    _GRAPH_CACHE.clear()
