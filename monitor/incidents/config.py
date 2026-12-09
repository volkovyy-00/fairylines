"""Env and timing knobs for the Better Stack writer (contracts/betterstack.md §11)."""

from __future__ import annotations

import os
from typing import Any

LEVEL_RANK = {"minor": 1, "major": 2, "critical": 3}

# Hard-coded paging flags — no env var may turn these on (betterstack.md §4.1, §8).
PAGING_FALSE: dict[str, bool] = {
    "call": False,
    "sms": False,
    "push": False,
    "critical_alert": False,
    "email": False,
}

HOST = "https://incidents.betterstack.com"
PART_OF_WINDOW_S = 600
STARTUP_GRACE_S = 120
STALE_POLL_S = 60
FORECAST_WAIT_S = 10
MIN_CALL_GAP_S = 2.0
BREAKER_WINDOW_S = 3600
BREAKER_MAX_CREATES = 6

# Test overrides (never set in production Render env).
_TEST_STARTUP_GRACE_S = "BETTERSTACK_TEST_STARTUP_GRACE_S"
_TEST_STALE_POLL_S = "BETTERSTACK_TEST_STALE_POLL_S"
_TEST_FORECAST_WAIT_S = "BETTERSTACK_TEST_FORECAST_WAIT_S"
_TEST_MIN_CALL_GAP_S = "BETTERSTACK_TEST_MIN_CALL_GAP_S"


def data_dir() -> str:
    return os.environ.get("DATA_DIR", "/var/data")


def derived_dir() -> str:
    return os.path.join(data_dir(), "derived")


def incidents_path() -> str:
    return os.path.join(derived_dir(), "incidents.json")


def featured_path() -> str:
    return os.path.join(derived_dir(), "featured.json")


def jam_path(jam_id: str) -> str:
    return os.path.join(derived_dir(), "jams", jam_id + ".json")


def detector_state_path() -> str:
    return os.path.join(derived_dir(), "detector_state.json")


def paused_path() -> str:
    return os.path.join(data_dir(), "betterstack.paused")


def breaker_path() -> str:
    return os.path.join(data_dir(), "betterstack.breaker")


def creates_log_path() -> str:
    return os.path.join(data_dir(), "betterstack.creates")


def _bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


def _float_env(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return float(raw)


def settings() -> dict[str, Any]:
    return {
        "token": os.environ.get("BETTERSTACK_TOKEN") or "",
        "requester_email": os.environ.get("BETTERSTACK_REQUESTER_EMAIL") or "",
        "autopost": _bool("BETTERSTACK_AUTOPOST", False),
        "dry_run": _bool("BETTERSTACK_DRY_RUN", True),
        "team_id": os.environ.get("BETTERSTACK_TEAM_ID") or "",
        "min_severity": (os.environ.get("BETTERSTACK_MIN_SEVERITY") or "major").strip().lower(),
        "max_open": _int("BETTERSTACK_MAX_OPEN", 3),
        "rehearsal": _bool("BETTERSTACK_REHEARSAL", False),
        "incident_url": os.environ.get("BETTERSTACK_INCIDENT_URL") or "",
        "startup_grace_s": _float_env(_TEST_STARTUP_GRACE_S, float(STARTUP_GRACE_S)),
        "stale_poll_s": _float_env(_TEST_STALE_POLL_S, float(STALE_POLL_S)),
        "forecast_wait_s": _float_env(_TEST_FORECAST_WAIT_S, float(FORECAST_WAIT_S)),
        "min_call_gap_s": _float_env(_TEST_MIN_CALL_GAP_S, MIN_CALL_GAP_S),
    }


def at_or_above_floor(level: str, floor: str) -> bool:
    return LEVEL_RANK.get(level, 0) >= LEVEL_RANK.get(floor, LEVEL_RANK["major"])
