"""Create/resolve payload builders (betterstack.md §4)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

from monitor.incidents import config

PRAGUE = ZoneInfo("Europe/Prague")
_MONTHS = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)


def parse_ts(value: str | int | float | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(int(value), tz=timezone.utc)
    s = str(value).strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def to_prague(dt: datetime) -> datetime:
    return dt.astimezone(PRAGUE)


def format_local(dt: datetime | None) -> str:
    if dt is None:
        return ""
    local = to_prague(dt)
    return local.strftime("%Y-%m-%dT%H:%M:%S") + local.strftime("%z").replace(
        "+0100", "+01:00"
    ).replace("+0200", "+02:00")


def event_date_label(t_start: str | None) -> str:
    """Prague date of t_start as '{D} {Mon}' (betterstack.md §9)."""
    dt = parse_ts(t_start)
    if dt is None:
        return "?"
    local = to_prague(dt)
    return f"{local.day} {_MONTHS[local.month - 1]}"


def title_prefix(*, mode: str, rehearsal: bool, event_date: str | None) -> str:
    parts: list[str] = []
    if rehearsal:
        parts.append("[TEST] ")
    if mode == "replay":
        parts.append(f"[REPLAY {event_date or '?'}] ")
    return "".join(parts)


def held_from_forecasts(forecasts: list[dict[str, Any]]) -> dict[int, int] | None:
    if not forecasts:
        return None
    frames = forecasts[0].get("frames") or []
    out: dict[int, int] = {}
    for fr in frames:
        if not isinstance(fr, dict):
            continue
        plus = fr.get("plus_min")
        if plus in (10, 20, 30):
            out[int(plus)] = int(fr.get("held") or 0)
    if not out:
        return None
    return out


def build_create_payload(
    jam: dict[str, Any],
    *,
    mode: str,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    cfg = cfg or config.settings()
    from_name = jam.get("from_name") or "?"
    to_name = jam.get("to_name") or "?"
    jam_id = jam.get("jam_id") or ""
    lines = list(jam.get("lines") or [])
    if not lines:
        observed = jam.get("observed") or []
        if observed and isinstance(observed[-1], dict):
            lines = list(observed[-1].get("lines") or [])
    n_queued = 0
    observed = jam.get("observed") or []
    if observed and isinstance(observed[-1], dict):
        n_queued = int(observed[-1].get("n_queued") or 0)
    sev = jam.get("severity") or {}
    level = sev.get("level") if isinstance(sev, dict) else jam.get("level")
    level = level or "major"
    signals: list[str] = []
    for tr in jam.get("transitions") or []:
        if isinstance(tr, dict) and tr.get("state") == "INCIDENT":
            signals = list(tr.get("signals") or ["E1", "E2"])
            break
    if not signals:
        signals = ["E1", "E2"]

    ed = event_date_label(jam.get("t_start"))
    prefix = title_prefix(mode=mode, rehearsal=bool(cfg["rehearsal"]), event_date=ed)
    name = f"{prefix}Tram jam: {from_name} to {to_name}"
    summary = (
        f"{prefix}Trams stalled {from_name} to {to_name}: "
        f"{n_queued} queued, lines {', '.join(lines) if lines else '—'}"
    )

    t_detect_local = format_local(parse_ts(jam.get("t_detect")))
    t_start_local = format_local(parse_ts(jam.get("t_start")))
    held = held_from_forecasts(list(jam.get("forecasts") or []))

    if mode == "replay":
        created_local = format_local(datetime.now(tz=timezone.utc))
        desc_head = (
            f"REPLAY of a recorded jam from {ed}. Posted on {created_local} "
            f"for the hackathon demo. Not live. "
        )
    else:
        desc_head = ""

    body_core = (
        f"Detected {t_detect_local}. Head tram stalled since {t_start_local}. "
        f"Signals: {', '.join(signals)}. Queued behind: {n_queued}. "
        f"Lines: {', '.join(lines) if lines else '—'}. Severity: {level}."
    )
    if held is not None:
        snow = (
            f" Snowdrift (MODELLED): +10 min {held.get(10, 0)} held, "
            f"+20 min {held.get(20, 0)}, +30 min {held.get(30, 0)}."
        )
    else:
        snow = ""
    description = desc_head + body_core + snow + " Hackathon demo, not an official notice."

    meta_lines = lines if lines else []
    payload = {
        "name": name,
        "summary": summary,
        "description": description,
        "requester_email": cfg["requester_email"],
        **config.PAGING_FALSE,
        "metadata": {
            "Jam": [jam_id],
            "Mode": [mode],
            "Severity": [level],
            "Lines": meta_lines,
            "Edge": [f"{from_name} to {to_name}"],
            "Source": ["fairylines-detector"],
        },
    }
    return payload


def incident_url(incident_id: str | None, *, mode: str, cfg: dict[str, Any] | None = None) -> str | None:
    cfg = cfg or config.settings()
    if not incident_id or mode == "replay":
        return None
    tmpl = cfg.get("incident_url") or ""
    if not tmpl.strip():
        return None
    return tmpl.replace("{incident_id}", incident_id)


def extract_incident_id(body: dict[str, Any] | None) -> str | None:
    if not body:
        return None
    data = body.get("data")
    if isinstance(data, dict):
        iid = data.get("id")
        if iid is not None:
            return str(iid)
    iid = body.get("id")
    return str(iid) if iid is not None else None


def extract_status(body: dict[str, Any] | None, default: str = "") -> str:
    if not body:
        return default
    data = body.get("data")
    if isinstance(data, dict):
        attrs = data.get("attributes") or {}
        if isinstance(attrs, dict) and attrs.get("status"):
            return str(attrs["status"])
        if data.get("status"):
            return str(data["status"])
    if body.get("status"):
        return str(body["status"])
    return default


def extract_attr_time(body: dict[str, Any] | None, key: str) -> str | None:
    if not body:
        return None
    data = body.get("data")
    if isinstance(data, dict):
        attrs = data.get("attributes") or {}
        if isinstance(attrs, dict) and attrs.get(key):
            return str(attrs[key])
    return None
