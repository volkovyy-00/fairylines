"""Atomic state file and pause/breaker persistence (betterstack.md §6, §8)."""

from __future__ import annotations

import json
import os
import threading
import time
from typing import Any

from monitor.incidents import config

_lock = threading.RLock()
_incidents: dict[str, dict[str, Any]] = {}
_paused = False
_breaker_tripped = False
_create_times: list[float] = []
_boot_ts: float | None = None
_last_call_ts = 0.0


def boot_ts() -> float | None:
    return _boot_ts


def set_boot_ts(ts: float | None) -> None:
    global _boot_ts
    _boot_ts = ts


def last_call_ts() -> float:
    return _last_call_ts


def set_last_call_ts(ts: float) -> None:
    global _last_call_ts
    _last_call_ts = ts


def _atomic_write(path: str, data: Any) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _read_json(path: str, default: Any) -> Any:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return default


def load() -> None:
    """Load incidents.json, pause and breaker flags from DATA_DIR."""
    global _incidents, _paused, _breaker_tripped, _create_times
    with _lock:
        raw = _read_json(config.incidents_path(), {})
        if not isinstance(raw, dict):
            raw = {}
        _incidents = {k: dict(v) for k, v in raw.items() if isinstance(v, dict)}
        _paused = os.path.exists(config.paused_path())
        br = _read_json(config.breaker_path(), {"tripped": False, "creates": []})
        _breaker_tripped = bool(br.get("tripped"))
        creates = br.get("creates") or []
        _create_times = [float(x) for x in creates if isinstance(x, (int, float))]


def save_incidents() -> None:
    with _lock:
        _atomic_write(config.incidents_path(), _incidents)


def get_all() -> dict[str, dict[str, Any]]:
    with _lock:
        return {k: dict(v) for k, v in _incidents.items()}


def get(jam_id: str) -> dict[str, Any] | None:
    with _lock:
        entry = _incidents.get(jam_id)
        return dict(entry) if entry is not None else None


def put(jam_id: str, entry: dict[str, Any], *, persist: bool = True) -> None:
    with _lock:
        _incidents[jam_id] = dict(entry)
        if persist:
            _atomic_write(config.incidents_path(), _incidents)


def delete(jam_id: str, *, persist: bool = True) -> None:
    with _lock:
        _incidents.pop(jam_id, None)
        if persist:
            _atomic_write(config.incidents_path(), _incidents)


def open_live_n() -> int:
    """Count live open+pending entries for the max-open guard."""
    with _lock:
        n = 0
        for e in _incidents.values():
            if e.get("mode") == "live" and e.get("state") in ("open", "pending"):
                n += 1
        return n


def is_paused() -> bool:
    with _lock:
        return _paused


def set_paused(value: bool) -> None:
    global _paused
    with _lock:
        _paused = value
        path = config.paused_path()
        if value:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write("1\n")
        else:
            try:
                os.remove(path)
            except OSError:
                pass


def breaker_tripped() -> bool:
    with _lock:
        return _breaker_tripped


def _persist_breaker() -> None:
    _atomic_write(
        config.breaker_path(),
        {"tripped": _breaker_tripped, "creates": list(_create_times)},
    )


def trip_breaker() -> None:
    global _breaker_tripped
    with _lock:
        _breaker_tripped = True
        _persist_breaker()


def clear_breaker() -> None:
    global _breaker_tripped, _create_times
    with _lock:
        _breaker_tripped = False
        _create_times = []
        _persist_breaker()


def record_create(now: float | None = None) -> None:
    """Count a sent create (success or 5xx). May trip the breaker."""
    global _breaker_tripped, _create_times
    t = time.time() if now is None else now
    with _lock:
        cutoff = t - config.BREAKER_WINDOW_S
        _create_times = [x for x in _create_times if x >= cutoff]
        _create_times.append(t)
        if len(_create_times) >= config.BREAKER_MAX_CREATES:
            _breaker_tripped = True
        _persist_breaker()


def create_count_in_window(now: float | None = None) -> int:
    t = time.time() if now is None else now
    with _lock:
        cutoff = t - config.BREAKER_WINDOW_S
        return sum(1 for x in _create_times if x >= cutoff)


def reset_for_tests() -> None:
    """Clear in-memory writer state (tests only)."""
    global _incidents, _paused, _breaker_tripped, _create_times, _boot_ts, _last_call_ts
    with _lock:
        _incidents = {}
        _paused = False
        _breaker_tripped = False
        _create_times = []
        _boot_ts = None
        _last_call_ts = 0.0


def utc_now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
