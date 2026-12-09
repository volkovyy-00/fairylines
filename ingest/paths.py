"""DATA_DIR helpers for lake and GTFS paths (7.2)."""

from __future__ import annotations

import os
from pathlib import Path

_DEFAULT_DATA_DIR = "/var/data"


def data_dir() -> Path:
    return Path(os.environ.get("DATA_DIR", _DEFAULT_DATA_DIR))


def lake_dir() -> Path:
    return data_dir() / "lake"


def gtfs_dir() -> Path:
    return data_dir() / "gtfs"


def derived_dir() -> Path:
    return data_dir() / "derived"
