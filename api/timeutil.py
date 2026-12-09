"""Prague local time helpers (December = +01:00)."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

PRAGUE = ZoneInfo("Europe/Prague")
UTC = timezone.utc


def now_ts() -> int:
    return int(datetime.now(tz=UTC).timestamp())


def prague_now() -> datetime:
    return datetime.now(tz=PRAGUE)


def prague_today() -> date:
    return prague_now().date()


def to_prague(ts: int) -> datetime:
    return datetime.fromtimestamp(ts, tz=UTC).astimezone(PRAGUE)


def prague_iso(ts: int) -> str:
    return to_prague(ts).isoformat(timespec="seconds")


def current_mark(ts: int | None = None) -> str:
    """Compact Prague local 5-min mark YYYYMMDDTHHMM."""
    dt = to_prague(ts if ts is not None else now_ts())
    minute = (dt.minute // 5) * 5
    dt = dt.replace(minute=minute, second=0, microsecond=0)
    return dt.strftime("%Y%m%dT%H%M")


def parse_mark(mark: str) -> datetime:
    """Parse YYYYMMDDTHHMM as Prague local."""
    dt = datetime.strptime(mark, "%Y%m%dT%H%M")
    return dt.replace(tzinfo=PRAGUE)


def first_mark_of_day(d: date) -> str:
    return datetime(d.year, d.month, d.day, 0, 0, tzinfo=PRAGUE).strftime(
        "%Y%m%dT%H%M"
    )


def mark_floor_ts(ts: int) -> int:
    """Epoch seconds of the Prague 5-min mark containing ts."""
    dt = to_prague(ts)
    minute = (dt.minute // 5) * 5
    floored = dt.replace(minute=minute, second=0, microsecond=0)
    return int(floored.astimezone(UTC).timestamp())


def chunk_window_start(day: str, hhmm: str) -> datetime:
    """Prague local start of a chunk path day + HHMM."""
    dt = datetime.strptime(f"{day}{hhmm}", "%Y-%m-%d%H%M")
    return dt.replace(tzinfo=PRAGUE)


def is_today_prague(day: str) -> bool:
    return day == prague_today().isoformat()


def iter_5min_marks(day: date) -> list[str]:
    start = datetime(day.year, day.month, day.day, 0, 0, tzinfo=PRAGUE)
    out: list[str] = []
    for i in range(288):  # 24*60/5
        out.append((start + timedelta(minutes=5 * i)).strftime("%H%M"))
    return out
