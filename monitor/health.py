"""Feed-health checks (contracts/detector.yaml feed_health)."""

from __future__ import annotations

import copy
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from monitor.types import Row

_REPO_ROOT = Path(__file__).resolve().parents[1]
_CFG_PATH = _REPO_ROOT / "contracts" / "detector.yaml"
_OVERRIDE: dict[str, Any] | None = None


@lru_cache(maxsize=1)
def _load_yaml() -> dict[str, Any]:
    with _CFG_PATH.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_detector_config() -> dict[str, Any]:
    """Return detector.yaml (mutable copy when overridden for tests)."""
    if _OVERRIDE is not None:
        return _OVERRIDE
    return _load_yaml()


def set_detector_config_override(cfg: dict[str, Any] | None) -> None:
    """Tests only: replace the loaded config (None clears)."""
    global _OVERRIDE
    _OVERRIDE = copy.deepcopy(cfg) if cfg is not None else None


def feed_health(
    http_ok: bool,
    snapshot_ts: int,
    feed_header_ts: int,
    now_ts: int,
    rows: list[Row],
) -> dict:
    """Evaluate feed_health checks. Thresholds come only from detector.yaml."""
    cfg = get_detector_config()["feed_health"]
    max_feed_age_s = int(cfg["max_feed_age_s"]["value"])
    min_trams = int(cfg["min_trams"]["value"])
    min_tram_fresh_pct = float(cfg["min_tram_fresh_pct"]["value"])
    fresh_window_s = int(cfg["fresh_window_s"]["value"])
    expect_http_ok = bool(cfg["last_poll_http_ok"]["value"])

    trams_n = len(rows)
    if trams_n == 0:
        tram_fresh_pct = 0.0
    else:
        fresh = sum(
            1
            for r in rows
            if r.get("vehicle_ts") is not None
            and snapshot_ts - int(r["vehicle_ts"]) <= fresh_window_s
        )
        tram_fresh_pct = 100.0 * fresh / trams_n

    failed: list[str] = []
    if expect_http_ok and not http_ok:
        failed.append("last_poll_http_ok")
    # Feed age: header vs now (and vs snapshot).
    if feed_header_ts is None or now_ts - int(feed_header_ts) > max_feed_age_s:
        failed.append("max_feed_age_s")
    elif snapshot_ts - int(feed_header_ts) > max_feed_age_s:
        failed.append("max_feed_age_s")
    if trams_n < min_trams:
        failed.append("min_trams")
    if tram_fresh_pct < min_tram_fresh_pct:
        failed.append("min_tram_fresh_pct")

    # Deduplicate while preserving order.
    seen: set[str] = set()
    failed_u: list[str] = []
    for name in failed:
        if name not in seen:
            seen.add(name)
            failed_u.append(name)

    return {
        "feed_ok": len(failed_u) == 0,
        "failed": failed_u,
        "trams_n": trams_n,
        "tram_fresh_pct": tram_fresh_pct,
    }
