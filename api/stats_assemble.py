"""Assemble /api/stats and refresh in-memory copy."""

from __future__ import annotations

import json
import logging
import os
from typing import Any

from api.store import STORE, load_featured_jam_id, load_manifest_from_disk
from api.timeutil import prague_now

log = logging.getLogger("api.stats")


def refresh_stats() -> dict[str, Any]:
    body = _assemble()
    STORE.set_stats(body)
    return body


def _assemble() -> dict[str, Any]:
    lake_part = {
        "snapshots": 0,
        "positions": 0,
        "stop_updates": 0,
        "trips": 0,
        "days": 0,
        "first_ts": None,
        "last_ts": None,
    }
    try:
        from ingest import lake  # type: ignore[attr-defined]

        lake_part = lake.stats()
    except Exception:
        manifest = STORE.manifest or load_manifest_from_disk()
        if manifest:
            lake_part = {
                "snapshots": int(manifest.get("snapshots") or 0),
                "positions": int(manifest.get("positions") or 0),
                "stop_updates": int(manifest.get("stop_updates") or 0),
                "trips": int(manifest.get("trips") or 0),
                "days": int(manifest.get("days") or 0),
                "first_ts": manifest.get("first_ts"),
                "last_ts": manifest.get("last_ts"),
            }
            STORE.set_manifest(manifest)

    lead = {"median_min": None, "n_with_alert": 0, "n_jams": 0}
    jams_per_day: list[Any] = []
    jams_per_day_max = None
    try:
        from api import config

        stats_path = config.derived_dir() / "stats.json"
        if stats_path.is_file():
            derived = json.loads(stats_path.read_text(encoding="utf-8"))
            lead = derived.get("lead") or lead
            jams_per_day = derived.get("jams_per_day") or []
            jams_per_day_max = derived.get("jams_per_day_max")
    except Exception:
        log.exception("derived stats read failed")

    jams = int(lead.get("n_jams") or 0)

    detector_version = 1
    try:
        from monitor.version import DETECTOR_VERSION

        detector_version = int(DETECTOR_VERSION)
        STORE.set_detector_version(detector_version)
    except Exception:
        pass

    feed_ok = STORE.feed_ok
    try:
        from monitor import live as monitor_live  # type: ignore[attr-defined]

        feed_ok = bool(monitor_live.feed_ok())
        STORE.set_feed_ok(feed_ok)
    except Exception:
        pass

    betterstack = {
        "autopost": _env_bool("BETTERSTACK_AUTOPOST", False),
        "dry_run": _env_bool("BETTERSTACK_DRY_RUN", True),
        "paused": False,
        "open_n": 0,
        "breaker_tripped": False,
    }
    try:
        from monitor.incidents import admin as bs_admin  # type: ignore[attr-defined]

        betterstack = bs_admin.stats_block()
    except Exception:
        pass

    featured = STORE.featured_jam_id
    if featured is None:
        featured = load_featured_jam_id()
        STORE.set_featured(featured)

    return {
        "snapshots": lake_part.get("snapshots", 0),
        "positions": lake_part.get("positions", 0),
        "stop_updates": lake_part.get("stop_updates", 0),
        "trips": lake_part.get("trips", 0),
        "days": lake_part.get("days", 0),
        "jams": jams,
        "lead": lead,
        "jams_per_day": jams_per_day,
        "jams_per_day_max": jams_per_day_max,
        "first_ts": lake_part.get("first_ts"),
        "last_ts": lake_part.get("last_ts"),
        "build": STORE.build_state(),
        "detector_version": detector_version,
        "feed_ok": feed_ok,
        "featured_jam_id": featured,
        "betterstack": betterstack,
        "stale_days": [],
    }


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


# referenced for freshness of empty incidents ts
_ = prague_now
