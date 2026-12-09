"""In-memory serving + LRU for jam files and chunks (kickoff DECIDED 3.3)."""

from __future__ import annotations

import json
import threading
from typing import Any

from cachetools import LRUCache

from api import config
from api.responses import dumps_gzip
from api.timeutil import prague_now


class MemoryStore:
    """Bytes rebuilt when the poller or build updates them; request path does no disk I/O."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.live_gz: bytes = dumps_gzip(_empty_live())
        self.live_body: dict[str, Any] = _empty_live()
        self.incidents_live: dict[str, Any] = _empty_incidents()
        self.topology: dict[str, Any] | None = None
        self.presets: dict[str, Any] | None = None
        self.stats: dict[str, Any] = _empty_stats()
        self.manifest: dict[str, Any] | None = None
        self.history_index_gz: bytes | None = None
        self.chunk_lru: LRUCache[str, bytes] = LRUCache(maxsize=config.CHUNK_LRU_SIZE)
        self.jam_lru: LRUCache[str, dict[str, Any]] = LRUCache(
            maxsize=config.JAM_LRU_SIZE
        )
        self.featured_jam_id: str | None = None
        self._build_proc_alive = False
        self.feed_ok: bool = False
        self.detector_version: int = 1

    # --- live / incidents -------------------------------------------------

    def set_live(self, body: dict[str, Any]) -> None:
        with self._lock:
            self.live_body = body
            self.live_gz = dumps_gzip(body)

    def set_incidents_live(self, body: dict[str, Any]) -> None:
        with self._lock:
            self.incidents_live = body

    def empty_incidents_refresh(self) -> None:
        """Keep serving a valid empty LiveIncidents until L4's monitor.live exists."""
        body = _empty_incidents()
        body["ts"] = prague_now().isoformat(timespec="seconds")
        body["feed_ok"] = self.feed_ok
        body["detector_version"] = self.detector_version
        self.set_incidents_live(body)

    # --- topology / presets -----------------------------------------------

    def set_topology(self, graph: dict[str, Any] | None) -> None:
        with self._lock:
            self.topology = graph

    def set_presets(self, presets: dict[str, Any] | None) -> None:
        with self._lock:
            self.presets = presets

    # --- stats / manifest / history ---------------------------------------

    def set_stats(self, stats: dict[str, Any]) -> None:
        with self._lock:
            self.stats = stats

    def set_manifest(self, manifest: dict[str, Any] | None) -> None:
        with self._lock:
            self.manifest = manifest

    def set_history_index_gz(self, raw: bytes | None) -> None:
        with self._lock:
            self.history_index_gz = raw

    def set_featured(self, jam_id: str | None) -> None:
        with self._lock:
            self.featured_jam_id = jam_id

    def set_feed_ok(self, ok: bool) -> None:
        with self._lock:
            self.feed_ok = ok

    def set_detector_version(self, version: int) -> None:
        with self._lock:
            self.detector_version = version

    # --- build state ------------------------------------------------------

    def set_build_alive(self, alive: bool) -> None:
        with self._lock:
            self._build_proc_alive = alive

    def build_state(self) -> str:
        """idle | running | interrupted per openapi BuildState."""
        marker = config.build_marker_path().exists()
        with self._lock:
            alive = self._build_proc_alive
        if alive:
            return "running"
        if marker:
            return "interrupted"
        return "idle"

    # --- LRU helpers ------------------------------------------------------

    def get_chunk_cached(self, key: str) -> bytes | None:
        with self._lock:
            return self.chunk_lru.get(key)

    def put_chunk_cached(self, key: str, data: bytes) -> None:
        with self._lock:
            self.chunk_lru[key] = data

    def get_jam_cached(self, jam_id: str) -> dict[str, Any] | None:
        with self._lock:
            return self.jam_lru.get(jam_id)

    def put_jam_cached(self, jam_id: str, body: dict[str, Any]) -> None:
        with self._lock:
            self.jam_lru[jam_id] = body

    def invalidate_jam(self, jam_id: str) -> None:
        with self._lock:
            self.jam_lru.pop(jam_id, None)

    def load_jam_file(self, jam_id: str) -> dict[str, Any] | None:
        cached = self.get_jam_cached(jam_id)
        if cached is not None:
            return cached
        path = config.jam_path(jam_id)
        if not path.is_file():
            return None
        try:
            body = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        self.put_jam_cached(jam_id, body)
        return body

    def load_chunk_file(self, day: str, hhmm: str) -> bytes | None:
        key = f"{day}/{hhmm}"
        cached = self.get_chunk_cached(key)
        if cached is not None:
            return cached
        path = config.chunks_dir() / day / f"{hhmm}.json.gz"
        if not path.is_file():
            return None
        try:
            data = path.read_bytes()
        except OSError:
            return None
        self.put_chunk_cached(key, data)
        return data


def _empty_live() -> dict[str, Any]:
    return {
        "ts": prague_now().isoformat(timespec="seconds"),
        "mode": "REPLAY",
        "fields": [
            "vehicle_id",
            "route_id",
            "trip_id",
            "lat",
            "lon",
            "bearing",
            "delay_s",
            "fix_ts",
        ],
        "v": [],
    }


def _empty_incidents() -> dict[str, Any]:
    return {
        "ts": prague_now().isoformat(timespec="seconds"),
        "feed_ok": False,
        "detector_version": 1,
        "jams": [],
        "watch": [],
        "no_signal": [],
        "bus_stalled": [],
        "tram_flags": [],
    }


def _empty_stats() -> dict[str, Any]:
    return {
        "snapshots": 0,
        "positions": 0,
        "stop_updates": 0,
        "trips": 0,
        "days": 0,
        "jams": 0,
        "lead": {"median_min": None, "n_with_alert": 0, "n_jams": 0},
        "jams_per_day": [],
        "jams_per_day_max": None,
        "first_ts": None,
        "last_ts": None,
        "build": "idle",
        "detector_version": 1,
        "feed_ok": False,
        "featured_jam_id": None,
        "betterstack": {
            "autopost": False,
            "dry_run": True,
            "paused": False,
            "open_n": 0,
            "breaker_tripped": False,
        },
        "stale_days": [],
    }


def load_manifest_from_disk() -> dict[str, Any] | None:
    path = config.data_dir() / "lake" / "manifest.json"
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def load_history_index_gz() -> bytes | None:
    path = config.derived_dir() / "history" / "index.json.gz"
    if not path.is_file():
        return None
    try:
        return path.read_bytes()
    except OSError:
        return None


def load_featured_jam_id() -> str | None:
    featured = config.derived_dir() / "featured.json"
    if featured.is_file():
        try:
            data = json.loads(featured.read_text(encoding="utf-8"))
            jam_id = data.get("jam_id")
            if isinstance(jam_id, str) and jam_id:
                return jam_id
        except (OSError, json.JSONDecodeError):
            pass
    candidates = config.derived_dir() / "demo_candidates.json"
    if candidates.is_file():
        try:
            rows = json.loads(candidates.read_text(encoding="utf-8"))
            if isinstance(rows, list) and rows:
                first = rows[0]
                if isinstance(first, dict) and isinstance(first.get("jam_id"), str):
                    return first["jam_id"]
                if isinstance(first, str):
                    return first
        except (OSError, json.JSONDecodeError):
            pass
    return None


def ensure_data_dirs() -> None:
    for p in (
        config.data_dir(),
        config.derived_dir(),
        config.derived_dir() / "jams",
        config.derived_dir() / "jams" / "_done",
        config.derived_dir() / "history",
        config.chunks_dir(),
        config.data_dir() / "lake",
        config.data_dir() / "gtfs",
    ):
        p.mkdir(parents=True, exist_ok=True)


STORE = MemoryStore()
