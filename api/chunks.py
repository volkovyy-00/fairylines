"""5-min chunk builder (contracts/chunks.md). Trams only, positions only."""

from __future__ import annotations

import gzip
import json
import logging
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Iterable

from api import config
from api.store import STORE
from api.timeutil import PRAGUE, UTC, is_today_prague, prague_today, to_prague

log = logging.getLogger("api.chunks")

RETENTION_S = 600
STEP_S = 10
STEPS_PER_CHUNK = 30  # 5 min / 10 s


def chunk_path(day: str, hhmm: str) -> Path:
    return config.chunks_dir() / day / f"{hhmm}.json.gz"


def build_chunk_from_rows(
    day: str,
    hhmm: str,
    snapshots: list[tuple[int, list[dict[str, Any]]]],
) -> dict[str, Any]:
    """
    Build one chunk body from ordered (snapshot_ts, rows) covering the 5-min window.
    snapshots may include a 600 s lookback before the window for retention.
    """
    start_local = datetime.strptime(f"{day}{hhmm}", "%Y-%m-%d%H%M").replace(
        tzinfo=PRAGUE
    )
    start_ts = int(start_local.astimezone(UTC).timestamp())
    step_times = [start_ts + i * STEP_S for i in range(STEPS_PER_CHUNK)]

    # vehicle_id -> (route_id, trip_id, last_lat_e5, last_lon_e5, last_fix_ts)
    state: dict[str, dict[str, Any]] = {}
    veh_order: list[str] = []
    veh_index: dict[str, int] = {}

    def ensure_veh(vid: str, route_id: str | None, trip_id: str | None) -> int:
        if vid in veh_index:
            return veh_index[vid]
        idx = len(veh_order)
        veh_order.append(vid)
        veh_index[vid] = idx
        state[vid] = {
            "route_id": route_id,
            "trip_id": trip_id,
            "lat_e5": None,
            "lon_e5": None,
            "fix_ts": None,
        }
        return idx

    # Apply lookback + window snapshots into per-step frames
    by_ts: dict[int, list[dict[str, Any]]] = {ts: rows for ts, rows in snapshots}

    # Seed state from lookback (before start_ts) and the step-0 snapshot
    for ts in sorted(t for t in by_ts if t <= start_ts):
        _apply_snapshot(state, ensure_veh, by_ts[ts], ts)

    f0: list[list[int] | None] = []
    # At step 0: positions of vehicles with fix within retention
    for vid in veh_order:
        st = state[vid]
        if (
            st["fix_ts"] is not None
            and start_ts - int(st["fix_ts"]) <= RETENTION_S
            and st["lat_e5"] is not None
        ):
            f0.append([int(st["lat_e5"]), int(st["lon_e5"])])
        else:
            f0.append(None)

    prev_pos: dict[str, tuple[int, int] | None] = {
        vid: (
            (int(state[vid]["lat_e5"]), int(state[vid]["lon_e5"]))
            if state[vid]["lat_e5"] is not None
            and state[vid]["fix_ts"] is not None
            and start_ts - int(state[vid]["fix_ts"]) <= RETENTION_S
            else None
        )
        for vid in veh_order
    }
    # Track who was on map at end of previous step (for gap clearing)
    on_map = {vid for vid, pos in prev_pos.items() if pos is not None}

    d: list[list[list[Any]]] = []
    for step_i in range(1, STEPS_PER_CHUNK):
        t = step_times[step_i]
        rows = by_ts.get(t, [])
        gap = t not in by_ts and step_i > 0
        # Missing snapshot: empty step; if gap, clear everyone who was on map
        if gap and not rows:
            # contracts/chunks.md: empty array for missing snapshot; after a gap,
            # first step writes [idx,null] for every vehicle that was on the map.
            # We treat consecutive missing ts as gap when no rows at this step time.
            clears = [[veh_index[vid], None] for vid in list(on_map) if vid in veh_index]
            for vid in list(on_map):
                prev_pos[vid] = None
            on_map.clear()
            d.append(clears)
            continue

        _apply_snapshot(state, ensure_veh, rows, t)
        # Extend f0 / prev_pos for new vehicles
        while len(f0) < len(veh_order):
            f0.append(None)
            prev_pos[veh_order[len(prev_pos)]] = None

        changes: list[list[Any]] = []
        seen_now: set[str] = set()
        for r in rows:
            vid = r["vehicle_id"]
            if not str(vid).startswith("service-0-"):
                continue
            idx = ensure_veh(vid, r.get("route_id"), r.get("trip_id"))
            while len(f0) < len(veh_order):
                f0.append(None)
            lat_e5 = _e5(r["lat"])
            lon_e5 = _e5(r["lon"])
            seen_now.add(vid)
            prev = prev_pos.get(vid)
            if prev is None:
                # First absolute row after null / leave
                changes.append([idx, lat_e5, lon_e5])
            else:
                dlat = lat_e5 - prev[0]
                dlon = lon_e5 - prev[1]
                if dlat != 0 or dlon != 0:
                    changes.append([idx, dlat, dlon])
            prev_pos[vid] = (lat_e5, lon_e5)
            on_map.add(vid)

        # Retention expiry: vehicles whose last fix is > 600 s before this step
        for vid in list(on_map):
            st = state.get(vid)
            if st is None or st["fix_ts"] is None:
                continue
            if t - int(st["fix_ts"]) > RETENTION_S:
                idx = veh_index[vid]
                changes.append([idx, None])
                prev_pos[vid] = None
                on_map.discard(vid)

        d.append(changes)

    # Rebuild f0 length to match veh
    while len(f0) < len(veh_order):
        f0.append(None)

    veh = [
        [
            vid,
            state[vid].get("route_id"),
            state[vid].get("trip_id"),
        ]
        for vid in veh_order
    ]
    return {
        "v": 1,
        "day": day,
        "start": start_local.isoformat(timespec="seconds"),
        "step_s": STEP_S,
        "veh": veh,
        "f0": f0,
        "d": d,
    }


def _e5(value: float) -> int:
    return int(round(float(value) * 100_000))


def _apply_snapshot(
    state: dict[str, dict[str, Any]],
    ensure_veh,
    rows: list[dict[str, Any]],
    ts: int,
) -> None:
    for r in rows:
        vid = r.get("vehicle_id")
        if not vid or not str(vid).startswith("service-0-"):
            continue
        ensure_veh(vid, r.get("route_id"), r.get("trip_id"))
        st = state[vid]
        st["route_id"] = r.get("route_id") or st.get("route_id")
        st["trip_id"] = r.get("trip_id") or st.get("trip_id")
        st["lat_e5"] = _e5(r["lat"])
        st["lon_e5"] = _e5(r["lon"])
        st["fix_ts"] = int(r.get("vehicle_ts") or ts)


def write_chunk(day: str, hhmm: str, body: dict[str, Any]) -> Path:
    path = chunk_path(day, hhmm)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    gz = gzip.compress(raw, compresslevel=9)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(gz)
    tmp.replace(path)
    STORE.put_chunk_cached(f"{day}/{hhmm}", gz)
    return path


def build_missing_chunks_for_day(day: date) -> int:
    """Build every missing closed chunk for a past day (never rebuild existing)."""
    day_s = day.isoformat()
    if is_today_prague(day_s):
        return build_today_closed_chunks(rebuild=False)

    try:
        from ingest import lake  # type: ignore[attr-defined]
    except Exception:
        log.warning("ingest.lake absent; skip chunk build for %s", day_s)
        return 0

    written = 0
    # Collect tram rows by 10 s snapshot within the day
    snaps: dict[int, list[dict[str, Any]]] = defaultdict(list)
    try:
        for snap in lake.iter_day(day):
            ts = int(snap["snapshot_ts"])
            rows = [
                r
                for r in snap.get("rows", [])
                if str(r.get("vehicle_id", "")).startswith("service-0-")
            ]
            snaps[ts] = rows
    except Exception:
        log.exception("iter_day failed for %s", day_s)
        return 0

    if not snaps:
        return 0

    marks = _marks_with_data(day, snaps)
    for hhmm in marks:
        path = chunk_path(day_s, hhmm)
        if path.is_file():
            continue
        start_local = datetime.strptime(f"{day_s}{hhmm}", "%Y-%m-%d%H%M").replace(
            tzinfo=PRAGUE
        )
        start_ts = int(start_local.astimezone(UTC).timestamp())
        end_ts = start_ts + 300
        window = [
            (ts, snaps[ts])
            for ts in sorted(snaps)
            if start_ts - RETENTION_S <= ts < end_ts
        ]
        body = build_chunk_from_rows(day_s, hhmm, window)
        write_chunk(day_s, hhmm, body)
        written += 1
    return written


def build_today_closed_chunks(*, rebuild: bool) -> int:
    """Today's closed chunks from lake (rebuild=True replaces poller holes)."""
    day = prague_today()
    day_s = day.isoformat()
    try:
        from ingest import lake  # type: ignore[attr-defined]
    except Exception:
        log.warning("ingest.lake absent; skip today chunk rebuild")
        return 0

    snaps: dict[int, list[dict[str, Any]]] = defaultdict(list)
    try:
        for snap in lake.iter_day(day):
            ts = int(snap["snapshot_ts"])
            rows = [
                r
                for r in snap.get("rows", [])
                if str(r.get("vehicle_id", "")).startswith("service-0-")
            ]
            snaps[ts] = rows
    except Exception:
        log.exception("iter_day failed for today")
        return 0

    now_ts = int(datetime.now(tz=UTC).timestamp())
    open_start = now_ts - (now_ts % 300)  # rough; prefer Prague mark
    from api.timeutil import mark_floor_ts

    open_start = mark_floor_ts(now_ts)

    written = 0
    for hhmm in _marks_with_data(day, snaps):
        start_local = datetime.strptime(f"{day_s}{hhmm}", "%Y-%m-%d%H%M").replace(
            tzinfo=PRAGUE
        )
        start_ts = int(start_local.astimezone(UTC).timestamp())
        if start_ts >= open_start:
            continue  # open chunk is poller-owned
        path = chunk_path(day_s, hhmm)
        if path.is_file() and not rebuild:
            continue
        end_ts = start_ts + 300
        window = [
            (ts, snaps[ts])
            for ts in sorted(snaps)
            if start_ts - RETENTION_S <= ts < end_ts
        ]
        body = build_chunk_from_rows(day_s, hhmm, window)
        write_chunk(day_s, hhmm, body)
        written += 1
    return written


def _marks_with_data(day: date, snaps: dict[int, list[dict[str, Any]]]) -> list[str]:
    marks: set[str] = set()
    for ts in snaps:
        local = to_prague(ts)
        if local.date() != day:
            continue
        minute = (local.minute // 5) * 5
        marks.add(f"{local.hour:02d}{minute:02d}")
    return sorted(marks)


def build_all_missing_closed_chunks() -> dict[str, int]:
    """Step 1 of POST /admin/build: every missing closed chunk from lake/positions."""
    counts: dict[str, int] = {}
    try:
        from ingest import lake  # type: ignore[attr-defined]

        manifest = lake.read_manifest()
    except Exception:
        manifest = STORE.manifest
        if manifest is None:
            from api.store import load_manifest_from_disk

            manifest = load_manifest_from_disk()

    if not manifest or not manifest.get("first_ts"):
        # Still try today from disk if lake is present
        n = build_today_closed_chunks(rebuild=True)
        if n:
            counts[prague_today().isoformat()] = n
        return counts

    first = datetime.fromisoformat(manifest["first_ts"].replace("Z", "+00:00"))
    first_day = first.astimezone(PRAGUE).date()
    today = prague_today()
    d = first_day
    while d < today:
        n = build_missing_chunks_for_day(d)
        if n:
            counts[d.isoformat()] = n
        d += timedelta(days=1)
    n_today = build_today_closed_chunks(rebuild=True)
    if n_today:
        counts[today.isoformat()] = n_today
    return counts


def chunk_cache_control(day: str, hhmm: str) -> str:
    from api import headers
    from api.timeutil import current_mark, prague_today

    if day != prague_today().isoformat():
        return headers.CHUNK_PAST
    mark = current_mark()
    day_compact = day.replace("-", "")
    chunk_mark = f"{day_compact}T{hhmm}"
    if chunk_mark >= mark:
        return headers.CHUNK_OPEN
    return headers.CHUNK_TODAY_CLOSED
