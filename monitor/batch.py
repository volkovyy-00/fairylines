"""Batch detector pass: POST /admin/build step 2 (component 7.4).

Writes derived/jams/{jam_id}.json, anomalies.parquet, demo_candidates.json,
history/index.json.gz and stats.json. Featured jam = first demo_candidates row
(kickoff DECIDED 3.6: detector pick, never pin). Recording gaps are never bridged
(kickoff DECIDED 3.12).
"""

from __future__ import annotations

import json
import logging
import os
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pyarrow as pa
import pyarrow.parquet as pq

from monitor.history import (
    BinAccumulator,
    build_history_index,
    merge_recording_gap,
    prague_iso,
    to_prague_iso,
    write_history_index,
)
from monitor.stats import (
    FLOOR,
    compute_stats,
    is_owner_jam,
    round_score,
    severity_sort_key,
    write_stats,
)
from monitor.types import StepContext
from monitor.version import DETECTOR_VERSION

log = logging.getLogger(__name__)

PRAGUE = ZoneInfo("Europe/Prague")
UTC = timezone.utc
TRAM_PREFIX = "service-0-"

# detector.yaml lead.* (thresholds never typed elsewhere)
_LEAD_CFG: dict[str, Any] | None = None

# detector.yaml lead.* values (fallback when PyYAML is not installed at runtime).
# Render installs requirements.txt only; PyYAML is currently requirements-dev.
_LEAD_CFG_FALLBACK = {
    "window_before_s": 900,
    "window_after_s": 3600,
    "poll_interval_s": 60,
}


def data_dir() -> Path:
    return Path(os.environ.get("DATA_DIR", "/var/data"))


def _load_lead_cfg() -> dict[str, Any]:
    global _LEAD_CFG
    if _LEAD_CFG is not None:
        return _LEAD_CFG
    path = Path(__file__).resolve().parents[1] / "contracts" / "detector.yaml"
    try:
        import yaml  # optional at runtime (not in requirements.txt today)

        with path.open(encoding="utf-8") as fh:
            doc = yaml.safe_load(fh)
        lead = doc["lead"]
        _LEAD_CFG = {
            "window_before_s": int(lead["window_before_s"]["value"]),
            "window_after_s": int(lead["window_after_s"]["value"]),
            "poll_interval_s": int(lead["poll_interval_s"]["value"]),
        }
    except Exception as exc:
        log.warning("lead cfg from detector.yaml unavailable (%s); using fallback", exc)
        _LEAD_CFG = dict(_LEAD_CFG_FALLBACK)
    return _LEAD_CFG


def _strip_diacritics(text: str) -> str:
    norm = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in norm if unicodedata.category(ch) != "Mn").casefold()


def _line_short(route_id: str | None) -> str | None:
    if not route_id:
        return None
    s = str(route_id)
    return s[1:] if s.startswith("L") else s


def _atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, path)


def _done_path(day: str) -> Path:
    return data_dir() / "derived" / "jams" / "_done" / day


def _day_done(day: str) -> bool:
    p = _done_path(day)
    if not p.is_file():
        return False
    try:
        return int(p.read_text(encoding="utf-8").strip()) == DETECTOR_VERSION
    except ValueError:
        return False


def _mark_done(day: str) -> None:
    p = _done_path(day)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(str(DETECTOR_VERSION), encoding="utf-8")


def _load_incidents_state() -> dict[str, Any]:
    path = data_dir() / "derived" / "incidents.json"
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _jam_file_path(jam_id: str) -> Path:
    return data_dir() / "derived" / "jams" / f"{jam_id}.json"


def _protected_jam(jam_id: str, incidents: dict[str, Any]) -> bool:
    """Never overwrite mode:live or a jam with an incidents.json entry."""
    if jam_id in incidents:
        return True
    path = _jam_file_path(jam_id)
    if not path.is_file():
        return False
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    return body.get("mode") == "live"


def _today_prague() -> date:
    return datetime.now(PRAGUE).date()


def _parse_day(day: str) -> date:
    return date.fromisoformat(day)


# ---------------------------------------------------------------------------
# Alerts + lead matching
# ---------------------------------------------------------------------------


def load_alerts(day: date | None = None) -> list[dict[str, Any]]:
    """Read lake/alerts parquet (no ingest helper exists; batch owns lead)."""
    root = data_dir() / "lake" / "alerts"
    if not root.is_dir():
        return []
    files = sorted(root.rglob("*.parquet"))
    if day is not None:
        # UTC partitions: Prague day spans dt=D-1 evening and dt=D
        d0 = (day.fromordinal(day.toordinal() - 1)).isoformat()
        d1 = day.isoformat()
        files = [f for f in files if f"dt={d0}" in str(f) or f"dt={d1}" in str(f)]
    rows: list[dict[str, Any]] = []
    for f in files:
        table = pq.read_table(f)
        for i in range(table.num_rows):
            row = {col: table.column(col)[i].as_py() for col in table.column_names}
            rows.append(row)
    return rows


def _alert_versions_by_id(alerts: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    by: dict[str, list[dict[str, Any]]] = {}
    for row in alerts:
        aid = row.get("alert_id")
        if not aid:
            continue
        by.setdefault(str(aid), []).append(row)
    for versions in by.values():
        versions.sort(key=lambda r: int(r.get("snapshot_ts") or 0))
    return by


def _stop_match(alert: dict[str, Any], from_name: str, to_name: str, stop_ids: set[str]) -> bool:
    header = _strip_diacritics(str(alert.get("header") or ""))
    for name in (from_name, to_name):
        if name and _strip_diacritics(name) in header:
            return True
    aids = alert.get("stop_ids") or []
    for sid in aids:
        if sid and sid in stop_ids:
            return True
    return False


def _line_match(alert: dict[str, Any], lines: set[str], from_name: str, to_name: str, stop_ids: set[str]) -> bool:
    if _stop_match(alert, from_name, to_name, stop_ids):
        return False
    routes = alert.get("route_ids") or []
    for rid in routes:
        short = _line_short(rid)
        if short and short in lines:
            return True
    return False


def _gap_overlaps_window(
    gaps: list[dict[str, Any]],
    win_start: int,
    win_end: int,
    first_ts_epoch: int | None,
) -> bool:
    """Outcome D: gap or start-of-recording falls inside the lead window."""
    if first_ts_epoch is not None and win_start < first_ts_epoch <= win_end:
        return True
    for g in gaps:
        gf = int(datetime.fromisoformat(str(g["from"]).replace("Z", "+00:00")).timestamp())
        gt = int(datetime.fromisoformat(str(g["to"]).replace("Z", "+00:00")).timestamp())
        if gf <= win_end and gt >= win_start:
            return True
    return False


def compute_official(
    jam: dict[str, Any],
    *,
    alerts: list[dict[str, Any]],
    gaps: list[dict[str, Any]],
    first_ts_epoch: int | None,
    t_clear_epoch: int,
) -> dict[str, Any]:
    """Lead matching per detector.yaml lead (outcomes D, C, A/B, R)."""
    cfg = _load_lead_cfg()
    t_start = int(jam["t_start_epoch"])
    t_detect = int(jam["t_detect_epoch"])
    win_start = t_start - cfg["window_before_s"]
    win_end = t_clear_epoch + cfg["window_after_s"]

    if _gap_overlaps_window(gaps, win_start, win_end, first_ts_epoch):
        return {
            "alert_id": None,
            "first_seen": None,
            "alert_start": None,
            "match": None,
            "outcome": "D",
            "lead_min": None,
            "lead_s": None,
        }

    from_name = jam["from_name"]
    to_name = jam["to_name"]
    stop_ids = set(jam.get("stop_ids") or [])
    if ">" in jam.get("jam_key", ""):
        a, b = jam["jam_key"].split(">", 1)
        stop_ids.update({a, b})
    lines = set(jam.get("lines") or [])

    by_id = _alert_versions_by_id(alerts)
    stop_candidates: list[tuple[int, str, dict[str, Any]]] = []
    line_candidates: list[tuple[int, str, dict[str, Any]]] = []

    for aid, versions in by_id.items():
        # candidate when any version lies in the window; first_seen = earliest stored
        first = versions[0]
        first_seen_ts = int(first.get("snapshot_ts") or 0)
        in_window = any(win_start <= int(v.get("snapshot_ts") or 0) <= win_end for v in versions)
        if not in_window:
            continue
        # use any version inside the window for match text (prefer earliest in window)
        probe = next(v for v in versions if win_start <= int(v.get("snapshot_ts") or 0) <= win_end)
        if _stop_match(probe, from_name, to_name, stop_ids) or _stop_match(first, from_name, to_name, stop_ids):
            stop_candidates.append((first_seen_ts, aid, first))
        elif _line_match(probe, lines, from_name, to_name, stop_ids) or _line_match(
            first, lines, from_name, to_name, stop_ids
        ):
            line_candidates.append((first_seen_ts, aid, first))

    stop_candidates.sort(key=lambda x: x[0])
    line_candidates.sort(key=lambda x: x[0])

    if not stop_candidates and not line_candidates:
        return {
            "alert_id": None,
            "first_seen": None,
            "alert_start": None,
            "match": None,
            "outcome": "C",
            "lead_min": None,
            "lead_s": None,
        }

    if stop_candidates:
        first_seen_ts, aid, first = stop_candidates[0]
        lead_s = first_seen_ts - t_detect - cfg["poll_interval_s"]
        lead_min = int(lead_s / 60)  # toward zero
        outcome = "A" if lead_min >= 1 else "B"
        alert_start = first.get("start")
        return {
            "alert_id": aid,
            "first_seen": to_prague_iso(first_seen_ts),
            "alert_start": int(alert_start) if alert_start is not None else None,
            "match": "stop",
            "outcome": outcome,
            "lead_min": lead_min,
            "lead_s": lead_s,
        }

    first_seen_ts, aid, first = line_candidates[0]
    alert_start = first.get("start")
    return {
        "alert_id": aid,
        "first_seen": to_prague_iso(first_seen_ts),
        "alert_start": int(alert_start) if alert_start is not None else None,
        "match": "line",
        "outcome": "R",
        "lead_min": None,
        "lead_s": None,
    }


# ---------------------------------------------------------------------------
# Area + jam file assembly
# ---------------------------------------------------------------------------


def build_area(owner: dict[str, Any], all_jams: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Area block for an owner jam (detector.yaml area)."""
    oid = owner["jam_id"]
    group = [owner] + [j for j in all_jams.values() if j.get("part_of") == oid]
    jam_ids = [j["jam_id"] for j in group]
    vehicles: set[str] = set()
    lines: set[str] = set()
    for j in group:
        for obs in j.get("observed") or []:
            vehicles.update(obs.get("vehicles") or [])
            lines.update(obs.get("lines") or [])
        vehicles.update(j.get("members") or [])
        lines.update(j.get("lines") or [])

    attached = [j for j in group if j["jam_id"] != oid]
    from_name = owner["from_name"]
    to_name = owner["to_name"]
    if not attached:
        name = from_name
    else:
        counts = {from_name: 0, to_name: 0}
        for j in attached:
            for n in (j.get("from_name"), j.get("to_name")):
                if n in counts:
                    counts[n] += 1
        if counts[from_name] > counts[to_name]:
            name = from_name
        elif counts[to_name] > counts[from_name]:
            name = to_name
        else:
            name = from_name

    return {
        "name": name,
        "jam_ids": jam_ids,
        "trams_n": len(vehicles),
        "lines": sorted(lines),
    }


def _replay_message(jam: dict[str, Any]) -> dict[str, Any]:
    lines_csv = ",".join(jam.get("lines") or [])
    return {
        "ts": jam["t_detect"],
        "type": "create",
        "title": f"Tram jam: {jam['from_name']} to {jam['to_name']}",
        "body": (
            f"Detected {jam['t_detect']}. Head tram stalled since {jam['t_start']}. "
            f"Queued behind: {jam.get('n_queued', 0)}. Lines: {lines_csv}. "
            f"Severity: {jam.get('severity', 'minor')}. Hackathon demo, not an official notice."
        ),
        "sent": False,
    }


def jam_record_to_file(
    jam: dict[str, Any],
    *,
    official: dict[str, Any],
    area: dict[str, Any] | None,
    forecasts: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "jam_id": jam["jam_id"],
        "jam_key": jam["jam_key"],
        "kind": "replayed_detection",
        "mode": "replay",
        "detector_version": DETECTOR_VERSION,
        "from_name": jam["from_name"],
        "to_name": jam["to_name"],
        "lat": float(jam.get("lat") or 0),
        "lon": float(jam.get("lon") or 0),
        "t_start": jam["t_start"],
        "t_detect": jam["t_detect"],
        "t_clear": jam.get("t_clear"),
        "severity": {
            "score": float(jam.get("severity_score") if jam.get("severity_score") is not None else jam.get("score") or 0),
            "level": jam.get("severity") or jam.get("level") or "minor",
        },
        "part_of": jam.get("part_of"),
        "area": area,
        "transitions": list(jam.get("transitions") or []),
        "observed": list(jam.get("observed") or []),
        "forecasts": list(forecasts or []),
        "messages": [_replay_message(jam)],
        "official": official,
        "betterstack": None,
    }


def anomaly_row_from_jam(
    jam: dict[str, Any],
    *,
    day: str,
    official: dict[str, Any],
    area_name: str,
) -> dict[str, Any]:
    return {
        "jam_id": jam["jam_id"],
        "jam_key": jam["jam_key"],
        "day": day,
        "from_name": jam["from_name"],
        "to_name": jam["to_name"],
        "area_name": area_name,
        "lat": float(jam.get("lat") or 0),
        "lon": float(jam.get("lon") or 0),
        "t_start": jam["t_start"],
        "t_detect": jam["t_detect"],
        "t_clear": jam.get("t_clear"),
        "n_queued": int(jam.get("n_queued") or 0),
        "lines": list(jam.get("lines") or []),
        "severity_score": float(
            jam.get("severity_score") if jam.get("severity_score") is not None else jam.get("score") or 0
        ),
        "severity": jam.get("severity") or jam.get("level") or "minor",
        "part_of": jam.get("part_of"),
        "kind": "replayed_detection",
        "mode": "replay",
        "official_alert_id": official.get("alert_id"),
        "alert_first_seen": official.get("first_seen"),
        "lead_outcome": official.get("outcome"),
        "evidence": [],
        "official": official,
        "edge": jam["jam_key"],
        "area": jam.get("area"),
    }


def write_anomalies_parquet(rows: list[dict[str, Any]], path: Path | None = None) -> Path:
    out = path or (data_dir() / "derived" / "anomalies.parquet")
    out.parent.mkdir(parents=True, exist_ok=True)
    cols = [
        "jam_id",
        "jam_key",
        "day",
        "from_name",
        "to_name",
        "area_name",
        "lat",
        "lon",
        "t_start",
        "t_detect",
        "t_clear",
        "n_queued",
        "lines",
        "severity_score",
        "severity",
        "part_of",
        "kind",
        "mode",
        "official_alert_id",
        "alert_first_seen",
        "lead_outcome",
        "evidence",
    ]
    data: dict[str, list[Any]] = {c: [] for c in cols}
    for r in rows:
        for c in cols:
            data[c].append(r.get(c))
    table = pa.table(data)
    tmp = out.with_suffix(".parquet.tmp")
    pq.write_table(table, tmp)
    os.replace(tmp, out)
    return out


def write_demo_candidates(rows: list[dict[str, Any]], path: Path | None = None) -> Path:
    owners = [r for r in rows if is_owner_jam(r)]
    owners.sort(key=severity_sort_key)
    out_rows = []
    for r in owners:
        item = {k: v for k, v in r.items() if k not in ("edge", "area")}
        out_rows.append(item)
    out = path or (data_dir() / "derived" / "demo_candidates.json")
    _atomic_write_json(out, out_rows)
    return out


# ---------------------------------------------------------------------------
# Jam accumulation from step() state
# ---------------------------------------------------------------------------


def _epoch_from_iso_or_int(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value)
    return int(datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp())


def _merge_jam_from_state(acc: dict[str, dict[str, Any]], jam_id: str, rec: dict[str, Any], snapshot_ts: int) -> None:
    """Merge one jam record from step state into the day accumulator."""
    cur = acc.get(jam_id)
    jam_key = rec.get("jam_key") or (jam_id.split("@", 1)[0] if "@" in jam_id else jam_id)
    from_name = rec.get("from_name") or ""
    to_name = rec.get("to_name") or ""
    if not from_name and ">" in jam_key:
        # names may come later from graph; keep placeholders empty until set
        pass

    t_start_iso = rec.get("t_start")
    t_detect_iso = rec.get("t_detect")
    t_start_epoch = _epoch_from_iso_or_int(rec.get("t_start_epoch") or t_start_iso) or snapshot_ts
    t_detect_epoch = _epoch_from_iso_or_int(rec.get("t_detect_epoch") or t_detect_iso) or snapshot_ts
    if t_start_iso is None:
        t_start_iso = prague_iso(t_start_epoch)
    if t_detect_iso is None:
        t_detect_iso = prague_iso(t_detect_epoch)

    t_clear = rec.get("t_clear")
    cleared_ts = rec.get("cleared_ts")
    if t_clear is None and cleared_ts is not None:
        t_clear = prague_iso(int(cleared_ts))

    n_queued = int(rec.get("n_queued") or 0)
    lines = list(rec.get("lines") or [])
    score = rec.get("score")
    if score is None and rec.get("severity_score") is not None:
        score = rec["severity_score"]
    if score is None:
        blocked_min = min(60.0, max(0.0, (snapshot_ts - t_start_epoch) / 60.0))
        score = round_score((1 + n_queued) * blocked_min)
    level = rec.get("level") or rec.get("severity") or "minor"

    if cur is None:
        acc[jam_id] = {
            "jam_id": jam_id,
            "jam_key": jam_key,
            "from_name": from_name,
            "to_name": to_name,
            "lat": rec.get("lat"),
            "lon": rec.get("lon"),
            "t_start": t_start_iso,
            "t_detect": t_detect_iso,
            "t_start_epoch": t_start_epoch,
            "t_detect_epoch": t_detect_epoch,
            "t_clear": t_clear,
            "cleared_ts": cleared_ts,
            "n_queued": n_queued,
            "lines": lines,
            "severity": level,
            "severity_score": float(score),
            "score": float(score),
            "level": level,
            "part_of": rec.get("part_of"),
            "owner": bool(rec.get("owner")),
            "members": list(rec.get("members") or []),
            "transitions": list(rec.get("transitions") or []),
            "observed": list(rec.get("observed") or []),
            "stop_ids": list(rec.get("stop_ids") or []),
            "state": rec.get("state"),
        }
        return

    # peak n_queued / score / level; union lines; append observed/transitions
    cur["n_queued"] = max(int(cur.get("n_queued") or 0), n_queued)
    cur["severity_score"] = max(float(cur.get("severity_score") or 0), float(score))
    cur["score"] = cur["severity_score"]
    from monitor.stats import LEVEL_RANK

    if LEVEL_RANK.get(level, 0) >= LEVEL_RANK.get(cur.get("severity") or "minor", 0):
        cur["severity"] = level
        cur["level"] = level
    cur["lines"] = sorted(set(cur.get("lines") or []) | set(lines))
    if from_name:
        cur["from_name"] = from_name
    if to_name:
        cur["to_name"] = to_name
    if rec.get("lat") is not None:
        cur["lat"] = rec["lat"]
    if rec.get("lon") is not None:
        cur["lon"] = rec["lon"]
    if rec.get("part_of") is not None and cur.get("part_of") is None:
        cur["part_of"] = rec["part_of"]
    if rec.get("owner"):
        cur["owner"] = True
    cur["members"] = list(rec.get("members") or cur.get("members") or [])
    # transitions / observed: prefer longer lists from state
    if len(rec.get("transitions") or []) >= len(cur.get("transitions") or []):
        cur["transitions"] = list(rec.get("transitions") or [])
    if len(rec.get("observed") or []) >= len(cur.get("observed") or []):
        cur["observed"] = list(rec.get("observed") or [])
    cur["t_clear"] = t_clear
    cur["cleared_ts"] = cleared_ts
    cur["state"] = rec.get("state") or cur.get("state")


def _ingest_events(acc: dict[str, dict[str, Any]], events: list[dict[str, Any]], snapshot_ts: int) -> None:
    for ev in events:
        if ev.get("type") != "jam":
            continue
        data = ev.get("data") or {}
        jam_id = data.get("jam_id")
        if not jam_id:
            continue
        et = data.get("type")
        rec = acc.get(jam_id)
        if rec is None and et == "incident":
            jam_key = data.get("jam_key") or jam_id.split("@", 1)[0]
            acc[jam_id] = {
                "jam_id": jam_id,
                "jam_key": jam_key,
                "from_name": data.get("from_name") or "",
                "to_name": data.get("to_name") or "",
                "lat": data.get("lat"),
                "lon": data.get("lon"),
                "t_start": prague_iso(data.get("t_start_epoch") or snapshot_ts),
                "t_detect": prague_iso(snapshot_ts),
                "t_start_epoch": int(data.get("t_start_epoch") or snapshot_ts),
                "t_detect_epoch": snapshot_ts,
                "t_clear": None,
                "cleared_ts": None,
                "n_queued": int(data.get("n_queued") or 0),
                "lines": list(data.get("lines") or []),
                "severity": data.get("level") or "minor",
                "severity_score": float(data.get("score") or 0),
                "score": float(data.get("score") or 0),
                "level": data.get("level") or "minor",
                "part_of": data.get("part_of"),
                "owner": bool(data.get("owner")),
                "members": list(data.get("members") or []),
                "transitions": [
                    {
                        "ts": prague_iso(snapshot_ts),
                        "state": "INCIDENT",
                        "signals": list(data.get("signals") or ["E1", "E2"]),
                    }
                ],
                "observed": [],
                "stop_ids": [],
                "state": "INCIDENT",
            }
            continue
        if rec is None:
            continue
        if et == "cleared":
            rec["t_clear"] = prague_iso(snapshot_ts)
            rec["cleared_ts"] = snapshot_ts
            rec["state"] = "CLEARED"
            rec["transitions"] = list(rec.get("transitions") or []) + [
                {"ts": prague_iso(snapshot_ts), "state": "CLEARED", "signals": list(data.get("signals") or [])}
            ]
        elif et in ("growing", "clearing", "incident"):
            state_map = {"growing": "GROWING", "clearing": "CLEARING", "incident": "INCIDENT"}
            rec["state"] = state_map[et]
            if data.get("n_queued") is not None:
                rec["n_queued"] = max(int(rec.get("n_queued") or 0), int(data["n_queued"]))
            if data.get("level"):
                from monitor.stats import LEVEL_RANK

                if LEVEL_RANK.get(data["level"], 0) >= LEVEL_RANK.get(rec.get("severity") or "minor", 0):
                    rec["severity"] = data["level"]
                    rec["level"] = data["level"]
            if data.get("lines"):
                rec["lines"] = sorted(set(rec.get("lines") or []) | set(data["lines"]))
            if data.get("part_of") is not None and rec.get("part_of") is None:
                rec["part_of"] = data["part_of"]


def _names_from_graph(graph: dict[str, Any], jam_key: str) -> tuple[str, str]:
    for edge in graph.get("edges") or []:
        if edge.get("id") == jam_key:
            return str(edge.get("from_name") or ""), str(edge.get("to_name") or "")
    return "", ""


# ---------------------------------------------------------------------------
# Day pass + run_batch
# ---------------------------------------------------------------------------


def _process_day(
    day: date,
    *,
    bins: BinAccumulator | None,
    gaps: list[dict[str, Any]],
    first_ts_epoch: int | None,
    alerts: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Run step over one Prague day; return jam_id -> accumulated record."""
    import ingest.lake as lake
    import sim
    from monitor.detector import step

    day_acc: dict[str, dict[str, Any]] = {}
    state: dict[str, Any] = {}
    last_ts: int | None = None

    zip_path = lake.gtfs_zip_for(day)
    graph = sim.build_segment_graph(zip_path, day)
    stop_times = sim.load_stop_times(zip_path, day)
    matcher = sim.EdgeMatcher(graph, stop_times)

    for snap in lake.iter_day(day):
        snapshot_ts = int(snap["snapshot_ts"])
        last_ts = snapshot_ts
        rows = list(snap.get("rows") or [])
        tram_rows = [r for r in rows if str(r.get("vehicle_id") or "").startswith(TRAM_PREFIX)]
        ctx = StepContext(
            snapshot_ts=snapshot_ts,
            feed_ok=True,  # detector.yaml feed_health.batch_rule
            gap_before=bool(snap.get("gap_before")),
            matcher=matcher,
            stop_times=stop_times,
            delays={},
        )
        state, events = step(state, tram_rows, ctx)
        _ingest_events(day_acc, events, snapshot_ts)
        jams = (state or {}).get("jams") or {}
        for jam_id, rec in jams.items():
            _merge_jam_from_state(day_acc, jam_id, rec, snapshot_ts)

        if bins is not None:
            open_n = sum(
                1
                for j in jams.values()
                if j.get("t_clear") is None and j.get("cleared_ts") is None and (j.get("state") or "") != "CLEARED"
            )
            bins.add_snapshot(
                snapshot_ts,
                (str(r["vehicle_id"]) for r in tram_rows if r.get("vehicle_id")),
                open_n,
            )

    # Fill names from graph; close open jams at last snapshot for lead window
    for jam in day_acc.values():
        if not jam.get("from_name") or not jam.get("to_name"):
            fn, tn = _names_from_graph(graph, jam["jam_key"])
            if fn:
                jam["from_name"] = fn
            if tn:
                jam["to_name"] = tn
        if jam.get("t_clear") is None and last_ts is not None:
            # still open at end of day: closed at last snapshot for lead (detector.yaml)
            jam["_lead_clear_epoch"] = last_ts
        else:
            jam["_lead_clear_epoch"] = int(jam.get("cleared_ts") or jam.get("t_detect_epoch") or last_ts or 0)

    # Attach official + area later (needs all jams of the day for area)
    for jam in day_acc.values():
        jam["official"] = compute_official(
            jam,
            alerts=alerts,
            gaps=gaps,
            first_ts_epoch=first_ts_epoch,
            t_clear_epoch=int(jam["_lead_clear_epoch"]),
        )

    for jam in day_acc.values():
        ownerish = jam.get("part_of") is None and is_owner_jam(
            {"part_of": jam.get("part_of"), "severity": jam.get("severity")}
        )
        if ownerish or jam.get("owner"):
            jam["area"] = build_area(jam, day_acc)
        else:
            jam["area"] = None

    return day_acc


def _featured_forecast(jam: dict[str, Any], day: date) -> list[dict[str, Any]]:
    try:
        import ingest.lake as lake
        import sim
    except Exception as exc:  # pragma: no cover
        log.warning("forecast skipped: %s", exc)
        return []
    try:
        zip_path = lake.gtfs_zip_for(day)
        graph = sim.build_segment_graph(zip_path, day)
        trips = sim.load_stop_times(zip_path, day)
        frames = sim.jam_forecast(jam["jam_key"], int(jam["t_detect_epoch"]), graph, trips, {})
        return [
            {
                "asof": jam["t_detect"],
                "delay_source": "timetable",
                "frames": frames,
            }
        ]
    except Exception as exc:
        log.warning("jam_forecast failed for %s: %s", jam.get("jam_id"), exc)
        return []


def run_batch(days: list[str]) -> dict[str, int]:
    """Batch pass over Prague days. Skips today and days whose _done holds DETECTOR_VERSION."""
    import ingest.lake as lake

    today = _today_prague()
    manifest = lake.read_manifest()
    first_ts = manifest.get("first_ts") or ""
    last_ts = manifest.get("last_ts") or ""
    first_ts_epoch = (
        int(datetime.fromisoformat(str(first_ts).replace("Z", "+00:00")).timestamp()) if first_ts else None
    )
    gaps = merge_recording_gap(list(manifest.get("gaps") or []))
    incidents = _load_incidents_state()

    # Load all alerts once (samples / lake are small enough for CORE)
    alerts = load_alerts()

    bins = BinAccumulator(first_ts or "2026-11-30T00:00:00+00:00", last_ts or first_ts or "2026-11-30T00:00:00+00:00")

    all_anomaly_rows: list[dict[str, Any]] = []
    # Keep prior days' anomalies if present so demo_candidates / stats cover the recording
    prior_path = data_dir() / "derived" / "anomalies.parquet"
    if prior_path.is_file():
        try:
            table = pq.read_table(prior_path)
            for i in range(table.num_rows):
                row = {col: table.column(col)[i].as_py() for col in table.column_names}
                all_anomaly_rows.append(row)
        except Exception as exc:
            log.warning("could not read prior anomalies: %s", exc)

    processed_days = 0
    new_jams = 0
    new_owners = 0
    recorded_day_set: set[str] = set()
    featured_jam: dict[str, Any] | None = None

    # Drop prior rows for days we are about to re-run
    days_to_run = []
    for day_s in days:
        d = _parse_day(day_s)
        if d >= today:
            continue
        if _day_done(day_s):
            recorded_day_set.add(day_s)
            continue
        days_to_run.append(day_s)

    if days_to_run:
        skip = set(days_to_run)
        all_anomaly_rows = [r for r in all_anomaly_rows if r.get("day") not in skip]

    for day_s in days_to_run:
        d = _parse_day(day_s)
        try:
            day_jams = _process_day(
                d,
                bins=bins,
                gaps=gaps,
                first_ts_epoch=first_ts_epoch,
                alerts=alerts,
            )
        except FileNotFoundError as exc:
            # Missing GTFS for early lake days (timetable rule) must not abort the
            # whole pass: otherwise derived/history and stats.json are never written
            # and /api/history/index stays 404 after a chunks-only soft-fail.
            log.warning("skip day %s (missing GTFS or lake inputs): %s", day_s, exc)
            continue
        except Exception:
            log.exception("skip day %s after batch day failure", day_s)
            continue

        processed_days += 1
        recorded_day_set.add(day_s)

        for jam_id, jam in day_jams.items():
            if _protected_jam(jam_id, incidents):
                continue
            official = jam["official"]
            area = jam.get("area")
            area_name = (area or {}).get("name") or jam.get("from_name") or ""
            if jam.get("part_of"):
                owner = day_jams.get(jam["part_of"])
                if owner and owner.get("area"):
                    area_name = owner["area"]["name"]
                elif owner:
                    area_name = owner.get("from_name") or area_name

            forecasts: list[dict[str, Any]] = []
            body = jam_record_to_file(jam, official=official, area=area, forecasts=forecasts)
            _atomic_write_json(_jam_file_path(jam_id), body)
            new_jams += 1
            row = anomaly_row_from_jam(jam, day=day_s, official=official, area_name=area_name)
            all_anomaly_rows.append(row)
            if is_owner_jam(row):
                new_owners += 1

        _mark_done(day_s)

    # Featured = top owner of whole recording (severity order); attach forecast once
    owners = [r for r in all_anomaly_rows if is_owner_jam(r)]
    owners.sort(key=severity_sort_key)
    if owners:
        top = owners[0]
        # reload jam file and attach forecast if empty
        path = _jam_file_path(top["jam_id"])
        if path.is_file() and not _protected_jam(top["jam_id"], incidents):
            body = json.loads(path.read_text(encoding="utf-8"))
            if not body.get("forecasts"):
                # rebuild minimal jam dict for forecast
                jam_meta = {
                    "jam_id": top["jam_id"],
                    "jam_key": top["jam_key"],
                    "t_detect": top["t_detect"],
                    "t_detect_epoch": _epoch_from_iso_or_int(top["t_detect"]),
                }
                body["forecasts"] = _featured_forecast(jam_meta, _parse_day(top["day"]))
                _atomic_write_json(path, body)

    write_anomalies_parquet(all_anomaly_rows)
    write_demo_candidates(all_anomaly_rows)

    # Fully recorded days: every processed day except the first calendar day of the recording
    all_days_sorted = sorted(recorded_day_set | {r["day"] for r in all_anomaly_rows if r.get("day")})
    first_day = None
    if first_ts:
        first_day = datetime.fromisoformat(str(first_ts).replace("Z", "+00:00")).astimezone(PRAGUE).date().isoformat()
    fully = {d for d in all_days_sorted if d != first_day}
    stats = compute_stats(all_anomaly_rows, fully_recorded_days=fully)
    write_stats(stats)

    t0, n_bins, open_bins = bins.finalize()
    # If we skipped all days (already done), rebuild empty bins length still OK
    index = build_history_index(
        first_ts=first_ts,
        last_ts=last_ts,
        gaps=gaps,
        anomaly_rows=all_anomaly_rows,
        bin_tram_counts=n_bins,
        bin_open_counts=open_bins,
        t0=t0,
        recorded_days=all_days_sorted,
        today=today,
        first_day_partial=True,
    )
    write_history_index(index)

    log.info(
        "batch done days=%s jams=%s owners=%s jams_total=%s lead_n=%s median_lead_min=%s jams_per_day_max=%s",
        processed_days,
        new_jams,
        new_owners,
        stats["lead"]["n_jams"],
        stats["lead"]["n_with_alert"],
        stats["lead"]["median_min"],
        stats["jams_per_day_max"],
    )
    return {"days": processed_days, "jams": new_jams, "owners": new_owners}
