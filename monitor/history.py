"""Whole-recording history index: derived/history/index.json.gz (schemas/history.json)."""

from __future__ import annotations

import gzip
import json
import os
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from zoneinfo import ZoneInfo

from monitor.stats import is_owner_jam, severity_sort_key
from monitor.version import DETECTOR_VERSION

PRAGUE = ZoneInfo("Europe/Prague")
STEP_S = 300
UTC = timezone.utc


def data_dir() -> Path:
    return Path(os.environ.get("DATA_DIR", "/var/data"))


def prague_dt(epoch_s: int | float) -> datetime:
    return datetime.fromtimestamp(int(epoch_s), tz=UTC).astimezone(PRAGUE)


def prague_iso(epoch_s: int | float) -> str:
    return prague_dt(epoch_s).isoformat(timespec="seconds")


def parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def to_prague_iso(value: str | datetime | int | float) -> str:
    """Convert manifest UTC / epoch / ISO into Prague +01:00 (conventions.md)."""
    if isinstance(value, (int, float)):
        return prague_iso(value)
    if isinstance(value, datetime):
        return value.astimezone(PRAGUE).isoformat(timespec="seconds")
    dt = parse_iso(value)
    return dt.astimezone(PRAGUE).isoformat(timespec="seconds")


def floor_bin_prague(epoch_s: int) -> datetime:
    """Start of the 5-min Prague bin that holds epoch_s."""
    local = prague_dt(epoch_s)
    minute = (local.minute // 5) * 5
    return local.replace(minute=minute, second=0, microsecond=0)


def bin_index(t0: datetime, epoch_s: int) -> int:
    local = prague_dt(epoch_s)
    delta = (local - t0).total_seconds()
    if delta < 0:
        return 0
    return int(delta // STEP_S)


def convert_gaps(gaps: Iterable[dict[str, Any]]) -> list[dict[str, str]]:
    """Manifest gaps (UTC) -> served Gap objects (Prague, from/to only)."""
    out: list[dict[str, str]] = []
    for gap in gaps:
        out.append(
            {
                "from": to_prague_iso(gap["from"]),
                "to": to_prague_iso(gap["to"]),
            }
        )
    return out


def area_name_for_mark(row: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> str:
    """Never-null area_name on every history mark (components.md 7.4 / history.json)."""
    if row.get("area") and isinstance(row["area"], dict) and row["area"].get("name"):
        return row["area"]["name"]
    if row.get("area_name"):
        return row["area_name"]
    part_of = row.get("part_of")
    if part_of:
        owner = by_id.get(part_of)
        if owner:
            if owner.get("area") and owner["area"].get("name"):
                return owner["area"]["name"]
            if owner.get("area_name"):
                return owner["area_name"]
            return owner.get("from_name") or row.get("from_name") or ""
    return row.get("from_name") or ""


def anomaly_to_mark(row: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
    return {
        "jam_id": row["jam_id"],
        "edge": row.get("edge") or row.get("jam_key"),
        "from_name": row["from_name"],
        "to_name": row["to_name"],
        "t_start": row["t_start"],
        "t_detect": row["t_detect"],
        "t_clear": row.get("t_clear"),
        "n_queued": int(row.get("n_queued") or 0),
        "lines": list(row.get("lines") or []),
        "severity": row.get("severity") or row.get("level") or "minor",
        "severity_score": float(row.get("severity_score") if row.get("severity_score") is not None else row.get("score") or 0),
        "part_of": row.get("part_of"),
        "kind": row.get("kind", "replayed_detection"),
        "area_name": area_name_for_mark(row, by_id),
    }


def day_door(day_rows: list[dict[str, Any]]) -> str | None:
    owners = [r for r in day_rows if is_owner_jam(r)]
    if not owners:
        return None
    owners.sort(key=severity_sort_key)
    return owners[0]["jam_id"]


def build_history_index(
    *,
    first_ts: str,
    last_ts: str,
    gaps: list[dict[str, Any]],
    anomaly_rows: list[dict[str, Any]],
    bin_tram_counts: list[int],
    bin_open_counts: list[int],
    t0: datetime | None = None,
    recorded_days: list[str] | None = None,
    today: date | None = None,
    first_day_partial: bool = True,
    detector_version: int = DETECTOR_VERSION,
) -> dict[str, Any]:
    """Assemble HistoryIndex. today entry is always last with door null (owner 7 Dec)."""
    first_epoch = int(parse_iso(first_ts).timestamp())
    t0_dt = t0 or floor_bin_prague(first_epoch)
    by_id = {r["jam_id"]: r for r in anomaly_rows}
    marks = [anomaly_to_mark(r, by_id) for r in anomaly_rows]

    if recorded_days is None:
        recorded_days = sorted({r["day"] for r in anomaly_rows})

    today_d = today or datetime.now(PRAGUE).date()
    today_s = today_d.isoformat()

    rows_by_day: dict[str, list[dict[str, Any]]] = {}
    for r in anomaly_rows:
        rows_by_day.setdefault(r["day"], []).append(r)

    days: list[dict[str, Any]] = []
    for i, day in enumerate(recorded_days):
        if day == today_s:
            continue
        days.append(
            {
                "day": day,
                "partial": bool(first_day_partial and i == 0),
                "door": day_door(rows_by_day.get(day, [])),
            }
        )
    days.append({"day": today_s, "partial": False, "door": None})

    n = list(bin_tram_counts)
    open_bins = list(bin_open_counts)
    if len(n) != len(open_bins):
        raise ValueError("n and open bin arrays must have the same length")

    return {
        "v": 1,
        "detector_version": detector_version,
        "first_ts": first_ts,
        "last_ts": last_ts,
        "t0": t0_dt.isoformat(timespec="seconds"),
        "step_s": STEP_S,
        "n": n,
        "open": open_bins,
        "gaps": convert_gaps(gaps),
        "jams": marks,
        "days": days,
    }


def empty_bins_for_range(first_ts: str, last_ts: str) -> tuple[datetime, list[int], list[int]]:
    first_epoch = int(parse_iso(first_ts).timestamp())
    last_epoch = int(parse_iso(last_ts).timestamp())
    t0 = floor_bin_prague(first_epoch)
    last_bin = floor_bin_prague(last_epoch)
    count = int((last_bin - t0).total_seconds() // STEP_S) + 1
    zeros = [0] * max(count, 1)
    return t0, list(zeros), list(zeros)


class BinAccumulator:
    """Collect tram and open-jam counts per 5-min Prague bin while iterating the lake."""

    def __init__(self, first_ts: str, last_ts: str) -> None:
        self.t0, self.n, self.open = empty_bins_for_range(first_ts, last_ts)
        self._tram_sets: list[set[str]] = [set() for _ in self.n]

    def ensure_index(self, idx: int) -> None:
        while idx >= len(self.n):
            self.n.append(0)
            self.open.append(0)
            self._tram_sets.append(set())

    def add_snapshot(self, snapshot_ts: int, tram_vehicle_ids: Iterable[str], open_jams: int) -> None:
        idx = bin_index(self.t0, snapshot_ts)
        self.ensure_index(idx)
        s = self._tram_sets[idx]
        for vid in tram_vehicle_ids:
            s.add(vid)
        self.n[idx] = len(s)
        self.open[idx] = open_jams

    def finalize(self) -> tuple[datetime, list[int], list[int]]:
        for i, s in enumerate(self._tram_sets):
            self.n[i] = len(s)
        return self.t0, self.n, self.open


def write_history_index(index: dict[str, Any], path: Path | None = None) -> Path:
    out = path or (data_dir() / "derived" / "history" / "index.json.gz")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".gz.tmp")
    payload = json.dumps(index, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with gzip.open(tmp, "wb") as fh:
        fh.write(payload)
    os.replace(tmp, out)
    return out


def merge_recording_gap(
    gaps: list[dict[str, Any]],
    *,
    gap_from: str = "2026-12-07T22:40:00+00:00",
    gap_to: str = "2026-12-08T14:12:00+00:00",
) -> list[dict[str, Any]]:
    """Ensure the known DNS outage hole is present (kickoff DECIDED 3.12).

    Does not invent frames; only adds the gap so history draws it and lead D can see it.
    """
    merged = list(gaps)
    target_from = parse_iso(gap_from)
    target_to = parse_iso(gap_to)
    for g in merged:
        gf = parse_iso(g["from"])
        gt = parse_iso(g["to"])
        # already covers the hole
        if gf <= target_from and gt >= target_to:
            return merged
        # overlaps substantially
        if gf <= target_to and gt >= target_from:
            return merged
    merged.append({"from": gap_from, "to": gap_to, "seconds": int((target_to - target_from).total_seconds())})
    merged.sort(key=lambda g: parse_iso(g["from"]))
    return merged
