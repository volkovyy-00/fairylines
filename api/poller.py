"""Single Golemio live poller (1 pid_feed / 10 s, alerts / 60 s)."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

from api import config
from api.decode import decode_pid_feed, rows_to_live_v
from api.store import STORE
from api.timeutil import now_ts, prague_iso

log = logging.getLogger("api.poller")

_delays: dict[str, int] = {}
_failed_streak = 0
_last_good_live: dict[str, Any] | None = None
_last_feed_header_ts = 0
_task: asyncio.Task[None] | None = None
_stop = asyncio.Event()


def latest_delays() -> dict[str, int]:
    """trip_id -> delay seconds for sim / forecasts."""
    return dict(_delays)


async def start_poller() -> None:
    """Start the one poller task. Call after sim.today_graph() when available."""
    global _task
    if _task is not None and not _task.done():
        return
    _stop.clear()
    _task = asyncio.create_task(_run(), name="golemio-poller")


async def stop_poller() -> None:
    global _task
    _stop.set()
    if _task is not None:
        _task.cancel()
        try:
            await _task
        except asyncio.CancelledError:
            pass
        _task = None


async def _run() -> None:
    backoff = 0.0
    last_alerts = 0.0
    timeout = httpx.Timeout(20.0, connect=10.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        while not _stop.is_set():
            loop_start = asyncio.get_running_loop().time()
            try:
                await _poll_once(client)
                backoff = 0.0
            except Exception:
                log.exception("poller cycle failed")
                backoff = max(config.MIN_BACKOFF_S, backoff * 2 if backoff else config.MIN_BACKOFF_S)

            now = asyncio.get_running_loop().time()
            if now - last_alerts >= config.ALERTS_INTERVAL_S:
                try:
                    await _poll_alerts(client)
                except Exception:
                    log.exception("alerts poll failed")
                last_alerts = now

            elapsed = asyncio.get_running_loop().time() - loop_start
            wait = max(0.0, config.POLL_INTERVAL_S - elapsed)
            if backoff:
                wait = max(wait, backoff)
                log.warning("poller backoff %.0fs", backoff)
            try:
                await asyncio.wait_for(_stop.wait(), timeout=wait)
                break
            except asyncio.TimeoutError:
                pass


async def _poll_once(client: httpx.AsyncClient) -> None:
    global _failed_streak, _last_good_live, _last_feed_header_ts, _delays

    key = config.golemio_key()
    headers = {"X-Access-Token": key} if key else {}
    fetch_ts = now_ts()
    http_ok = False
    rows: list[dict[str, Any]] = []
    feed_header_ts = _last_feed_header_ts
    delays: dict[str, int] = dict(_delays)

    try:
        resp = await client.get(config.GOLEMIO_PID_FEED, headers=headers)
        if resp.status_code == 429 or resp.status_code >= 500:
            retry_after = resp.headers.get("Retry-After")
            wait = config.MIN_BACKOFF_S
            if retry_after:
                try:
                    wait = max(wait, int(retry_after))
                except ValueError:
                    pass
            log.warning(
                "golemio pid_feed status=%s; honouring backoff >= %ss",
                resp.status_code,
                wait,
            )
            await asyncio.sleep(wait)
            _on_failed_poll(fetch_ts, feed_header_ts, delays)
            return
        resp.raise_for_status()
        rows, delays, feed_header_ts = decode_pid_feed(
            resp.content, snapshot_ts=fetch_ts
        )
        http_ok = True
        _delays = delays
        _last_feed_header_ts = feed_header_ts
    except Exception:
        log.exception("pid_feed fetch/decode failed")
        _on_failed_poll(fetch_ts, feed_header_ts, delays)
        return

    _failed_streak = 0
    live = {
        "ts": prague_iso(fetch_ts),
        "mode": "LIVE",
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
        "v": rows_to_live_v(rows, delays),
    }
    _last_good_live = live
    STORE.set_live(live)
    STORE.set_feed_ok(True)

    try:
        from api import today_chunks

        today_chunks.on_poll_rows(rows, fetch_ts)
    except Exception:
        log.exception("today chunk update failed")

    _call_monitor_on_poll(rows, fetch_ts, http_ok, feed_header_ts, delays)
    _refresh_incidents_from_monitor()


def _on_failed_poll(
    fetch_ts: int, feed_header_ts: int, delays: dict[str, int]
) -> None:
    global _failed_streak
    _failed_streak += 1
    if _failed_streak >= config.FAILED_POLLS_FOR_REPLAY and _last_good_live is not None:
        body = dict(_last_good_live)
        body["mode"] = "REPLAY"
        STORE.set_live(body)
    STORE.set_feed_ok(False)
    _call_monitor_on_poll([], fetch_ts, False, feed_header_ts, delays)
    _refresh_incidents_from_monitor()


def _call_monitor_on_poll(
    rows: list[dict[str, Any]],
    snapshot_ts: int,
    http_ok: bool,
    feed_header_ts: int,
    delays: dict[str, int],
) -> None:
    try:
        from monitor import live as monitor_live  # type: ignore[attr-defined]

        monitor_live.on_poll(rows, snapshot_ts, http_ok, feed_header_ts, delays)
    except Exception:
        # Absent until L4 merges; chunks-only mode.
        pass


def _refresh_incidents_from_monitor() -> None:
    try:
        from monitor import live as monitor_live  # type: ignore[attr-defined]

        body = monitor_live.current_live_body()
        STORE.set_incidents_live(body)
        try:
            STORE.set_feed_ok(bool(monitor_live.feed_ok()))
        except Exception:
            pass
    except Exception:
        STORE.empty_incidents_refresh()


async def _poll_alerts(client: httpx.AsyncClient) -> None:
    key = config.golemio_key()
    headers = {"X-Access-Token": key} if key else {}
    resp = await client.get(config.GOLEMIO_ALERTS, headers=headers)
    if resp.status_code == 429 or resp.status_code >= 500:
        retry_after = resp.headers.get("Retry-After")
        wait = config.MIN_BACKOFF_S
        if retry_after:
            try:
                wait = max(wait, int(retry_after))
            except ValueError:
                pass
        log.warning("golemio alerts status=%s; sleep %ss", resp.status_code, wait)
        await asyncio.sleep(wait)
        return
    resp.raise_for_status()
    # Alerts are consumed by the detector when L4 is present; keep the fetch on schedule.
    try:
        from monitor import live as monitor_live  # type: ignore[attr-defined]

        if hasattr(monitor_live, "on_alerts"):
            monitor_live.on_alerts(resp.content)  # type: ignore[attr-defined]
    except Exception:
        pass
