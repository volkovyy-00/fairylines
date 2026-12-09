"""Today's open (and recently closed) chunks maintained by the live poller."""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any

from api.chunks import (
    RETENTION_S,
    STEPS_PER_CHUNK,
    STEP_S,
    build_chunk_from_rows,
    write_chunk,
)
from api.timeutil import mark_floor_ts, prague_today, to_prague

log = logging.getLogger("api.today_chunks")

# snapshot_ts -> tram rows (kept for today + retention)
_snaps: dict[int, list[dict[str, Any]]] = defaultdict(list)
_last_closed_mark: str | None = None


def on_poll_rows(rows: list[dict[str, Any]], snapshot_ts: int) -> None:
    """Update today's open chunk on every poll; seal closed marks once."""
    global _last_closed_mark
    trams = [
        r for r in rows if str(r.get("vehicle_id", "")).startswith("service-0-")
    ]
    # Floor snapshot to 10 s step for stable chunk steps
    step_ts = snapshot_ts - (snapshot_ts % STEP_S)
    _snaps[step_ts] = trams

    # Drop old snapshots (keep ~15 min lookback)
    cutoff = step_ts - (RETENTION_S + 600)
    for ts in list(_snaps):
        if ts < cutoff:
            del _snaps[ts]

    day = prague_today().isoformat()
    open_start = mark_floor_ts(snapshot_ts)
    local = to_prague(open_start)
    hhmm = f"{local.hour:02d}{local.minute:02d}"

    # Seal the previous closed mark once when we roll into a new window
    prev_start = open_start - 300
    prev_local = to_prague(prev_start)
    if prev_local.date() == prague_today():
        prev_hhmm = f"{prev_local.hour:02d}{prev_local.minute:02d}"
        if _last_closed_mark != prev_hhmm:
            _write_window(day, prev_hhmm, prev_start)
            _last_closed_mark = prev_hhmm

    _write_window(day, hhmm, open_start)


def _write_window(day: str, hhmm: str, start_ts: int) -> None:
    end_ts = start_ts + STEPS_PER_CHUNK * STEP_S
    window = [
        (ts, _snaps[ts])
        for ts in sorted(_snaps)
        if start_ts - RETENTION_S <= ts < end_ts
    ]
    body = build_chunk_from_rows(day, hhmm, window)
    write_chunk(day, hhmm, body)


def reset_for_tests() -> None:
    global _last_closed_mark
    _snaps.clear()
    _last_closed_mark = None
