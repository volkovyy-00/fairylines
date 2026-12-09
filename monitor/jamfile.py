"""Atomic per-jam file updates under DATA_DIR/derived/jams/."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from threading import Lock

_lock = Lock()


def _data_dir() -> Path:
    return Path(os.environ.get("DATA_DIR", "/var/data"))


def jam_path(jam_id: str) -> Path:
    return _data_dir() / "derived" / "jams" / f"{jam_id}.json"


def update_jam_file(jam_id: str, patch: dict) -> None:
    """Replace top-level keys in patch; write atomically under one process lock."""
    path = jam_path(jam_id)
    with _lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            with path.open(encoding="utf-8") as f:
                body = json.load(f)
        else:
            body = {}
        body.update(patch)
        fd, tmp_name = tempfile.mkstemp(
            dir=str(path.parent), prefix=".jam-", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(body, f, ensure_ascii=False, separators=(",", ":"))
                f.write("\n")
            os.replace(tmp_name, path)
        except Exception:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise
