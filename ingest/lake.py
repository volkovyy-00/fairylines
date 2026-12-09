"""Lake reader, manifest stats, and GTFS zip selection (7.2 CORE)."""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator
from zoneinfo import ZoneInfo

import duckdb

from ingest.paths import data_dir, gtfs_dir, lake_dir

PRAGUE = ZoneInfo("Europe/Prague")
_GTFS_NAME = re.compile(r"^PID_GTFS_(\d{4}-\d{2}-\d{2})\.zip$")


def _connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("SET memory_limit='1.5GB'")
    con.execute("SET threads=2")
    return con


def _assert_positions_types(con: duckdb.DuckDBPyConnection, glob: str) -> None:
    """Build-time cast check: snapshot_ts/vehicle_ts BIGINT, start_date VARCHAR."""
    rows = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{glob}')").fetchall()
    by_name = {r[0]: r[1].upper() for r in rows}
    for col in ("snapshot_ts", "vehicle_ts"):
        t = by_name.get(col, "")
        if "BIGINT" not in t and "INT64" not in t:
            raise TypeError(f"lake positions {col} must be BIGINT, got {t!r}")
    start_t = by_name.get("start_date", "")
    if "VARCHAR" not in start_t and "STRING" not in start_t and "UTF8" not in start_t:
        raise TypeError(f"lake positions start_date must be VARCHAR, got {start_t!r}")


def read_manifest() -> dict:
    path = lake_dir() / "manifest.json"
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def stats() -> dict:
    m = read_manifest()
    return {
        "snapshots": m["snapshots"],
        "positions": m["positions"],
        "stop_updates": m["stop_updates"],
        "trips": m["trips"],
        "days": m["days"],
        "first_ts": m["first_ts"],
        "last_ts": m["last_ts"],
    }


def _feed_end_date(gtfs_zip: Path) -> date | None:
    import csv
    import io
    import zipfile

    with zipfile.ZipFile(gtfs_zip) as zf:
        if "feed_info.txt" not in zf.namelist():
            return None
        raw = zf.read("feed_info.txt").decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(raw)))
    if not rows:
        return None
    end = rows[0].get("feed_end_date") or ""
    if len(end) != 8 or not end.isdigit():
        return None
    return date(int(end[:4]), int(end[4:6]), int(end[6:8]))


def gtfs_zip_for(day: date) -> Path:
    """Newest DATA_DIR/gtfs/PID_GTFS_YYYY-MM-DD.zip dated <= day with feed_end_date >= day."""
    root = gtfs_dir()
    if not root.is_dir():
        raise FileNotFoundError(f"gtfs dir missing: {root}")
    candidates: list[tuple[date, Path]] = []
    for path in root.iterdir():
        m = _GTFS_NAME.match(path.name)
        if not m or not path.is_file():
            continue
        zip_day = date.fromisoformat(m.group(1))
        if zip_day > day:
            continue
        end = _feed_end_date(path)
        if end is None or end < day:
            continue
        candidates.append((zip_day, path))
    if not candidates:
        raise FileNotFoundError(f"no GTFS zip for service date {day} under {root}")
    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1]


def _gap_threshold_s(manifest: dict | None = None) -> int:
    m = manifest if manifest is not None else read_manifest()
    raw = m.get("gap_threshold_s", 60)
    try:
        return int(raw)
    except (TypeError, ValueError):
        return 60


def _to_prague_iso(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(PRAGUE).isoformat(
        timespec="seconds"
    )


def _parse_iso(s: str) -> datetime:
    return datetime.fromisoformat(s)


def _positions_globs(day: date) -> list[str]:
    """Parquet globs for UTC partitions D-1 and D (Prague day may span both)."""
    root = lake_dir() / "positions"
    out: list[str] = []
    for d in (day - timedelta(days=1), day):
        part = root / f"dt={d.isoformat()}"
        if part.is_dir() and any(part.glob("*.parquet")):
            out.append(str(part / "*.parquet").replace("'", "''"))
    return out


def _row_dict(names: list[str], values: tuple) -> dict:
    row = dict(zip(names, values, strict=True))
    # Normalise dt to string YYYY-MM-DD when DuckDB returns a date.
    if "dt" in row and row["dt"] is not None and not isinstance(row["dt"], str):
        row["dt"] = row["dt"].isoformat() if hasattr(row["dt"], "isoformat") else str(row["dt"])
    return row


def _snapshot_ts_list(day: date) -> list[int]:
    globs = _positions_globs(day)
    if not globs:
        return []
    con = _connect()
    try:
        union = " UNION ALL BY NAME ".join(
            f"SELECT CAST(snapshot_ts AS BIGINT) AS snapshot_ts FROM read_parquet('{g}')"
            for g in globs
        )
        q = f"""
        SELECT DISTINCT snapshot_ts
        FROM ({union})
        WHERE date(timezone('Europe/Prague', to_timestamp(snapshot_ts))) = DATE '{day.isoformat()}'
        ORDER BY snapshot_ts
        """
        return [int(r[0]) for r in con.execute(q).fetchall()]
    finally:
        con.close()


def gaps_for_day(day: date) -> list[dict]:
    """Gaps on a Prague calendar day from consecutive snapshot_ts and manifest gaps[].

    Kickoff 3.12: two consecutive distinct snapshot_ts more than gap_threshold_s apart
    are a gap (even if missing from the manifest). Manifest gaps that touch the day
    are included too. Times are Prague +01:00; `seconds` is internal.
    """
    manifest = read_manifest()
    threshold = _gap_threshold_s(manifest)
    gaps: dict[tuple[int, int], dict] = {}

    stamps = _snapshot_ts_list(day)
    for prev, cur in zip(stamps, stamps[1:]):
        delta = cur - prev
        if delta > threshold:
            gaps[(prev, cur)] = {
                "from": _to_prague_iso(prev),
                "to": _to_prague_iso(cur),
                "seconds": delta,
            }

    day_start = datetime(day.year, day.month, day.day, tzinfo=PRAGUE)
    day_end = day_start + timedelta(days=1)
    for g in manifest.get("gaps") or []:
        try:
            g_from = _parse_iso(g["from"])
            g_to = _parse_iso(g["to"])
        except (KeyError, TypeError, ValueError):
            continue
        if g_to.astimezone(PRAGUE) <= day_start or g_from.astimezone(PRAGUE) >= day_end:
            continue
        from_ts = int(g_from.timestamp())
        to_ts = int(g_to.timestamp())
        key = (from_ts, to_ts)
        if key not in gaps:
            seconds = g.get("seconds")
            if seconds is None:
                seconds = to_ts - from_ts
            gaps[key] = {
                "from": g_from.astimezone(PRAGUE).isoformat(timespec="seconds"),
                "to": g_to.astimezone(PRAGUE).isoformat(timespec="seconds"),
                "seconds": int(seconds),
            }

    return [gaps[k] for k in sorted(gaps)]


def iter_day(day: date) -> Iterator[dict]:
    """One Snapshot per distinct snapshot_ts, ascending, Prague calendar day.

    Each item: {"snapshot_ts": int, "gap_before": bool, "rows": [Row, ...]}.
    gap_before is True when the previous distinct snapshot_ts is more than
    gap_threshold_s earlier (kickoff 3.12), or a manifest gap ends just before it.
    """
    globs = _positions_globs(day)
    if not globs:
        return

    manifest = read_manifest()
    threshold = _gap_threshold_s(manifest)
    manifest_gap_ends: list[int] = []
    for g in manifest.get("gaps") or []:
        try:
            manifest_gap_ends.append(int(_parse_iso(g["to"]).timestamp()))
        except (KeyError, TypeError, ValueError):
            continue

    con = _connect()
    try:
        for g in globs:
            _assert_positions_types(con, g)

        union = " UNION ALL BY NAME ".join(
            f"SELECT * FROM read_parquet('{g}')" for g in globs
        )
        q = f"""
        SELECT
          CAST(snapshot_ts AS BIGINT) AS snapshot_ts,
          vehicle_id,
          trip_id,
          route_id,
          CAST(start_date AS VARCHAR) AS start_date,
          lat,
          lon,
          bearing,
          speed,
          current_stop_sequence,
          CAST(vehicle_ts AS BIGINT) AS vehicle_ts,
          raw_file,
          dt
        FROM ({union})
        WHERE date(timezone('Europe/Prague', to_timestamp(CAST(snapshot_ts AS BIGINT))))
              = DATE '{day.isoformat()}'
        ORDER BY snapshot_ts, vehicle_id
        """
        result = con.execute(q)
        names = [d[0] for d in result.description]
        prev_ts: int | None = None
        buf: list[dict] = []
        cur_ts: int | None = None

        def flush() -> dict | None:
            nonlocal buf, cur_ts, prev_ts
            if cur_ts is None:
                return None
            gap_before = False
            if prev_ts is not None and (cur_ts - prev_ts) > threshold:
                gap_before = True
            else:
                for end in manifest_gap_ends:
                    # Manifest gap ends just before this snapshot (within one poll step).
                    if 0 <= cur_ts - end <= threshold:
                        gap_before = True
                        break
            out = {"snapshot_ts": cur_ts, "gap_before": gap_before, "rows": buf}
            prev_ts = cur_ts
            buf = []
            return out

        while True:
            row = result.fetchone()
            if row is None:
                snapped = flush()
                if snapped is not None:
                    yield snapped
                break
            d = _row_dict(names, row)
            ts = int(d["snapshot_ts"])
            if cur_ts is None:
                cur_ts = ts
            elif ts != cur_ts:
                snapped = flush()
                if snapped is not None:
                    yield snapped
                cur_ts = ts
            buf.append(d)
    finally:
        con.close()
