"""In-process event bus (ring of last 500)."""

from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta, timezone
from threading import Lock

from monitor.types import Event

_PRAGUE = timezone(timedelta(hours=1))
_RING_SIZE = 500
_lock = Lock()
_seq = 0
_ring: deque[Event] = deque(maxlen=_RING_SIZE)


def _prague_iso(snapshot_ts: int) -> str:
    return datetime.fromtimestamp(snapshot_ts, tz=_PRAGUE).isoformat()


def publish(event_type: str, data: dict, snapshot_ts: int) -> Event:
    """Append one Event to the ring and return it."""
    global _seq
    with _lock:
        _seq += 1
        event: Event = {
            "seq": _seq,
            "ts": _prague_iso(snapshot_ts),
            "type": event_type,
            "data": dict(data),
        }
        if "snapshot_ts" not in event["data"]:
            event["data"]["snapshot_ts"] = snapshot_ts
        _ring.append(event)
        return event


def read_since(seq: int) -> list[Event]:
    """Return ring events with seq > the given value."""
    with _lock:
        return [e for e in list(_ring) if int(e["seq"]) > seq]


def _reset_for_tests() -> None:
    global _seq
    with _lock:
        _seq = 0
        _ring.clear()
