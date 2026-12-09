"""Helpers to patch per-jam files via monitor.jamfile (owner 7.4) or direct I/O."""

from __future__ import annotations

import json
import os
from typing import Any

from monitor.incidents import config


def read_jam(jam_id: str) -> dict[str, Any] | None:
    path = config.jam_path(jam_id)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def update_jam(jam_id: str, patch: dict[str, Any]) -> None:
    """Write messages/kind/betterstack through jamfile when present, else atomic local write."""
    try:
        from monitor.jamfile import update_jam_file  # type: ignore

        update_jam_file(jam_id, patch)
        return
    except ImportError:
        pass
    path = config.jam_path(jam_id)
    current = read_jam(jam_id) or {}
    current.update(patch)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(current, f, ensure_ascii=False, separators=(",", ":"))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def publish_incident(data: dict[str, Any], snapshot_ts: int) -> None:
    try:
        from monitor.bus import publish  # type: ignore

        publish("incident", data, snapshot_ts)
    except ImportError:
        pass


def write_featured(jam_id: str) -> None:
    path = config.featured_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"jam_id": jam_id}, f, ensure_ascii=False, separators=(",", ":"))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def ensure_forecast_for_featured(jam_id: str, jam: dict[str, Any]) -> dict[str, Any]:
    """If featured jam has empty forecasts, call sim.jam_forecast once (Forecast write rule)."""
    forecasts = jam.get("forecasts") or []
    if forecasts:
        return jam
    try:
        from sim.engine import jam_forecast  # type: ignore
        from sim.graph import today_graph  # type: ignore
        from sim.timetable import today_stop_times  # type: ignore
    except ImportError:
        return jam
    jam_key = jam.get("jam_key") or jam_id.split("@", 1)[0]
    t_detect = jam.get("t_detect")
    try:
        frames = jam_forecast(jam_key, t_detect, today_graph(), today_stop_times(), {})
    except Exception:
        return jam
    if not frames:
        return jam
    patch = {
        "forecasts": [
            {
                "asof": t_detect,
                "delay_source": "timetable",
                "frames": frames,
            }
        ]
    }
    update_jam(jam_id, patch)
    refreshed = read_jam(jam_id)
    return refreshed or jam
