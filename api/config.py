"""Env and paths for the API process. Secrets stay in env vars by name only."""

from __future__ import annotations

import os
from pathlib import Path

GOLEMIO_PID_FEED = (
    "https://api.golemio.cz/v2/vehiclepositions/gtfsrt/pid_feed.pb"
)
GOLEMIO_ALERTS = (
    "https://api.golemio.cz/v2/vehiclepositions/gtfsrt/alerts.pb"
)

POLL_INTERVAL_S = 10
ALERTS_INTERVAL_S = 60
MIN_BACKOFF_S = 30
FAILED_POLLS_FOR_REPLAY = 2

BODY_LIMIT_BYTES = 100 * 1024 * 1024  # 100 MB upload cap

CLOSURE_RATE_LIMIT = "300/minute"
# Kickoff DECIDED 3.3: no 1,200/min general per-IP limit (venue Wi-Fi = one IP).

IP_HEADER = "CF-Connecting-IP"

CHUNK_LRU_SIZE = 256
JAM_LRU_SIZE = 128


def data_dir() -> Path:
    return Path(os.environ.get("DATA_DIR", "/var/data"))


def golemio_key() -> str:
    return os.environ.get("GOLEMIO_KEY", "")


def admin_token() -> str:
    return os.environ.get("ADMIN_TOKEN", "")


def upload_token() -> str:
    return os.environ.get("RENDER_UPLOAD_TOKEN", "")


def derived_dir() -> Path:
    return data_dir() / "derived"


def chunks_dir() -> Path:
    return data_dir() / "chunks" / "v1"


def build_marker_path() -> Path:
    return data_dir() / "build.running"


def jam_path(jam_id: str) -> Path:
    return derived_dir() / "jams" / f"{jam_id}.json"
