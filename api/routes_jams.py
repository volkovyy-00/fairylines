"""Per-jam file, anomalies day list, history index."""

from __future__ import annotations

import json
import re
from datetime import date
from typing import Any

from fastapi import APIRouter

from api import config, headers
from api.responses import error_response, gzip_json_response, json_response
from api.store import STORE
from api.timeutil import is_today_prague, prague_today

router = APIRouter(tags=["jams"])

_JAM_ID_RE = re.compile(r"^[^>@/:]+>[^>@/:]+@\d{8}T\d{6}Z$")
_DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@router.get("/api/incident/{jam_id:path}")
@router.head("/api/incident/{jam_id:path}")
def get_incident(jam_id: str):
    # FastAPI gives decoded path; jam_id may contain > and @
    if not _JAM_ID_RE.match(jam_id):
        return error_response(
            400,
            "bad_jam_id",
            "jam_id must look like stop>stop@YYYYMMDDTHHMMSSZ.",
        )
    body = STORE.load_jam_file(jam_id)
    if body is None:
        return error_response(404, "not_found", f"No jam file for {jam_id}.")

    featured = STORE.featured_jam_id
    open_or_featured = False
    if jam_id == featured:
        open_or_featured = True
    elif body.get("t_clear") is None and body.get("mode") == "live":
        open_or_featured = True
    cache = headers.S10 if open_or_featured else headers.S3600
    return json_response(body, cache)


@router.get("/api/anomalies/{day}")
@router.head("/api/anomalies/{day}")
def get_anomalies(day: str):
    if not _DAY_RE.match(day):
        return error_response(400, "bad_day", "day must be YYYY-MM-DD.")
    try:
        date.fromisoformat(day)
    except ValueError:
        return error_response(400, "bad_day", "day must be YYYY-MM-DD.")

    cache = headers.S60 if is_today_prague(day) else headers.S3600

    if is_today_prague(day):
        body = _today_anomalies()
        return json_response(body, cache)

    # Past day: from anomalies.parquet or a day json if present
    body = _past_anomalies(day)
    if body is None:
        return error_response(
            404,
            "not_found",
            f"No anomalies for {day} yet.",
        )
    return json_response(body, cache)


@router.get("/api/history/index")
@router.head("/api/history/index")
def get_history_index():
    raw = STORE.history_index_gz
    if raw is None:
        from api.store import load_history_index_gz

        raw = load_history_index_gz()
        STORE.set_history_index_gz(raw)
    if raw is None:
        return error_response(
            404,
            "not_found",
            "History index has not been built yet.",
        )
    return gzip_json_response(raw, headers.HISTORY, already_gzipped=True)


def _today_anomalies() -> dict[str, Any]:
    """Build today's anomaly list from live per-jam files (module-interfaces.md)."""
    jams_dir = config.derived_dir() / "jams"
    items: list[dict[str, Any]] = []
    if jams_dir.is_dir():
        today = prague_today().isoformat()
        for path in jams_dir.glob("*.json"):
            try:
                jam = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if jam.get("mode") != "live":
                continue
            t_start = jam.get("t_start") or ""
            if not str(t_start).startswith(today):
                # t_start is Prague ISO; also accept if jam_id date matches today UTC-ish
                continue
            items.append(_anomaly_from_jam(jam))
    items.sort(
        key=lambda j: (
            -_sev_rank(j.get("severity")),
            -(j.get("severity_score") or 0),
            j.get("t_start") or "",
        )
    )
    door = None
    for j in items:
        if j.get("part_of") is None and _sev_rank(j.get("severity")) >= _floor_rank():
            door = j.get("jam_id")
            break
    gaps: list[Any] = []
    return {"day": prague_today().isoformat(), "jams": items, "gaps": gaps, "door": door}


def _past_anomalies(day: str) -> dict[str, Any] | None:
    # Prefer a derived JSON sidecar if batch wrote one; else parquet
    side = config.derived_dir() / "anomalies" / f"{day}.json"
    if side.is_file():
        try:
            return json.loads(side.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    parquet = config.derived_dir() / "anomalies.parquet"
    if not parquet.is_file():
        return None
    try:
        import pyarrow.parquet as pq

        table = pq.read_table(parquet)
        rows = table.to_pylist()
    except Exception:
        return None
    day_rows = [r for r in rows if r.get("day") == day]
    if not day_rows:
        return None
    jams = []
    for r in day_rows:
        jams.append(
            {
                "jam_id": r.get("jam_id"),
                "edge": r.get("jam_key") or r.get("edge"),
                "from_name": r.get("from_name"),
                "to_name": r.get("to_name"),
                "t_start": r.get("t_start"),
                "t_detect": r.get("t_detect"),
                "t_clear": r.get("t_clear"),
                "n_queued": r.get("n_queued"),
                "lines": r.get("lines") or [],
                "severity": r.get("severity"),
                "severity_score": r.get("severity_score"),
                "part_of": r.get("part_of"),
                "kind": r.get("kind"),
                "area_name": r.get("area_name"),
            }
        )
    jams.sort(
        key=lambda j: (
            -_sev_rank(j.get("severity")),
            -(j.get("severity_score") or 0),
            j.get("t_start") or "",
        )
    )
    door = None
    for j in jams:
        if j.get("part_of") is None and _sev_rank(j.get("severity")) >= _floor_rank():
            door = j.get("jam_id")
            break
    return {"day": day, "jams": jams, "gaps": [], "door": door}


def _anomaly_from_jam(jam: dict[str, Any]) -> dict[str, Any]:
    observed = jam.get("observed") or []
    n_queued = 0
    lines: set[str] = set()
    for o in observed:
        n_queued = max(n_queued, int(o.get("n_queued") or 0))
        for ln in o.get("lines") or []:
            lines.add(str(ln))
    area = jam.get("area")
    area_name = None
    if isinstance(area, dict):
        area_name = area.get("name")
    if area_name is None and jam.get("part_of"):
        owner = STORE.load_jam_file(jam["part_of"])
        if owner and isinstance(owner.get("area"), dict):
            area_name = owner["area"].get("name")
    if area_name is None:
        area_name = jam.get("from_name")
    sev = jam.get("severity") or {}
    return {
        "jam_id": jam.get("jam_id"),
        "edge": jam.get("jam_key") or jam.get("edge"),
        "from_name": jam.get("from_name"),
        "to_name": jam.get("to_name"),
        "t_start": jam.get("t_start"),
        "t_detect": jam.get("t_detect"),
        "t_clear": jam.get("t_clear"),
        "n_queued": n_queued,
        "lines": sorted(lines),
        "severity": sev.get("level") if isinstance(sev, dict) else sev,
        "severity_score": sev.get("score") if isinstance(sev, dict) else jam.get("severity_score"),
        "part_of": jam.get("part_of"),
        "kind": jam.get("kind"),
        "area_name": area_name,
    }


def _sev_rank(level: Any) -> int:
    order = {"critical": 4, "major": 3, "moderate": 2, "minor": 1}
    if isinstance(level, str):
        return order.get(level.lower(), 0)
    return 0


def _floor_rank() -> int:
    return 3  # major
