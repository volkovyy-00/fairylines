"""derived/stats.json counters written by the batch pass (component 7.4)."""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any

LEVEL_RANK = {"critical": 3, "major": 2, "minor": 1}
FLOOR = "major"


def data_dir() -> Path:
    return Path(os.environ.get("DATA_DIR", "/var/data"))


def is_owner_jam(row: dict[str, Any], floor: str = FLOOR) -> bool:
    """Owner jam: part_of null and level at or above the floor (always major)."""
    if row.get("part_of") is not None:
        return False
    level = row.get("severity") or row.get("level")
    return LEVEL_RANK.get(level, 0) >= LEVEL_RANK.get(floor, 0)


def severity_sort_key(row: dict[str, Any]) -> tuple:
    """Highest level, then highest score, then earliest t_start (severity.md)."""
    level = row.get("severity") or row.get("level") or "minor"
    score = float(row.get("severity_score") if row.get("severity_score") is not None else row.get("score") or 0)
    t_start = row.get("t_start") or ""
    return (-LEVEL_RANK.get(level, 0), -score, t_start)


def median(values: list[float | int]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    if n % 2:
        return float(ordered[mid])
    return (float(ordered[mid - 1]) + float(ordered[mid])) / 2.0


def compute_stats(
    anomaly_rows: list[dict[str, Any]],
    *,
    fully_recorded_days: set[str] | None = None,
) -> dict[str, Any]:
    """Build derived/stats.json body from anomaly rows (all batch-built days).

    lead.n_jams = all jams; n_with_alert = outcomes A|B only; median over those.
    jams_per_day_max = max owners on a fully recorded day (floor major).
    stale_days is always [] in CORE.
    """
    by_day: dict[str, dict[str, int]] = {}
    lead_mins: list[int] = []
    n_with_alert = 0

    for row in anomaly_rows:
        day = row["day"]
        bucket = by_day.setdefault(day, {"all": 0, "owners": 0})
        bucket["all"] += 1
        if is_owner_jam(row):
            bucket["owners"] += 1
        outcome = row.get("lead_outcome")
        if outcome in ("A", "B"):
            n_with_alert += 1
            lm = row.get("lead_min")
            if lm is None and isinstance(row.get("official"), dict):
                lm = row["official"].get("lead_min")
            if lm is not None:
                lead_mins.append(int(lm))

    jams_per_day = [
        {"day": day, "all": counts["all"], "owners": counts["owners"]}
        for day, counts in sorted(by_day.items())
    ]

    if fully_recorded_days is None:
        fully_recorded_days = set(by_day)

    owners_for_max = [
        e["owners"] for e in jams_per_day if e["day"] in fully_recorded_days
    ]
    jams_per_day_max = max(owners_for_max) if owners_for_max else 0

    return {
        "lead": {
            "median_min": median(lead_mins),
            "n_with_alert": n_with_alert,
            "n_jams": len(anomaly_rows),
        },
        "jams_per_day": jams_per_day,
        "jams_per_day_max": jams_per_day_max,
        "stale_days": [],
    }


def write_stats(stats: dict[str, Any], path: Path | None = None) -> Path:
    out = path or (data_dir() / "derived" / "stats.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(stats, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, out)
    return out


def round_score(score: float) -> float:
    """Half-up to 1 decimal (severity.md choice 1)."""
    return math.floor(score * 10 + 0.5) / 10.0
