"""Lone-tram and bus/trolley stall flags (CORE)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from monitor.health import get_detector_config

_PRAGUE = timezone(timedelta(hours=1))


def prague_iso(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=_PRAGUE).isoformat()


def line_label(route_id: str | None) -> str:
    if not route_id:
        return ""
    return route_id[1:] if route_id.startswith("L") else route_id


def vehicle_kind(vehicle_id: str) -> str | None:
    cfg = get_detector_config()["vehicle_id_prefixes"]
    for kind, spec in cfg.items():
        prefix = spec["prefix"]
        if vehicle_id.startswith(prefix):
            return kind
    return None


def tram_flags_list(state: dict) -> list[dict]:
    """Build tram_flags[] items from detector state."""
    out: list[dict] = []
    for item in state.get("tram_flags", {}).values():
        out.append(
            {
                "vehicle_id": item["vehicle_id"],
                "line": item["line"],
                "lat": item["lat"],
                "lon": item["lon"],
                "since_ts": prague_iso(int(item["since_ts"])),
                "still_s": int(item["still_s"]),
                "jam_key": item["jam_key"],
            }
        )
    out.sort(key=lambda x: x["vehicle_id"])
    return out


def bus_stalled_list(state: dict) -> list[str]:
    """Build bus_stalled[] vehicle ids from detector state."""
    ids = sorted(state.get("bus_flags", {}).keys())
    return ids


def no_signal_list(state: dict) -> list[str]:
    return sorted(state.get("no_signal", []))


def empty_flag_state() -> dict[str, Any]:
    return {"tram_flags": {}, "bus_flags": {}, "no_signal": []}
