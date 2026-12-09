"""App lifespan: dirs, graph/presets, monitor.live.start, poller, pool."""

from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import FastAPI

from api.build_job import reload_derived_into_store
from api.poller import start_poller, stop_poller
from api.pool_setup import ensure_pool, shutdown_pool
from api.stats_assemble import refresh_stats
from api.store import STORE, ensure_data_dirs, load_manifest_from_disk
from api.timeutil import prague_today

log = logging.getLogger("api.lifecycle")

_service_date: str | None = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    global _service_date
    ensure_data_dirs()
    STORE.set_manifest(load_manifest_from_disk())
    STORE.empty_incidents_refresh()
    reload_derived_into_store()
    refresh_stats()

    loop = asyncio.get_running_loop()

    async def _boot() -> None:
        try:
            await loop.run_in_executor(None, _load_graph_and_pool)
        except Exception:
            log.exception("graph/pool boot failed")
        try:
            _start_monitor_live()
        except Exception:
            log.exception("monitor.live.start failed")
        if os.environ.get("FAIRYLINES_DISABLE_POLLER") == "1":
            log.info("poller disabled by FAIRYLINES_DISABLE_POLLER")
        else:
            # Poller starts only after today_graph() returned (or failed).
            await start_poller()

    boot_task = asyncio.create_task(_boot(), name="api-boot")
    rollover_task = asyncio.create_task(_date_rollover_loop(), name="api-rollover")
    try:
        yield
    finally:
        await stop_poller()
        rollover_task.cancel()
        boot_task.cancel()
        for t in (rollover_task, boot_task):
            try:
                await t
            except asyncio.CancelledError:
                pass
        shutdown_pool()


def _load_graph_and_pool() -> None:
    global _service_date
    try:
        import sim

        graph = sim.today_graph()
        STORE.set_topology(graph)
        day = prague_today().isoformat()
        _service_date = day
        try:
            presets = sim.resolve_presets(graph)
            STORE.set_presets({"service_date": day, "presets": presets})
        except Exception:
            log.exception("resolve_presets failed")
        ensure_pool()
        log.info("topology ready: %s edges", len((graph or {}).get("edges") or []))
    except Exception:
        log.exception("today_graph unavailable; topology stays not_ready")


def _start_monitor_live() -> None:
    try:
        from monitor import live as monitor_live

        monitor_live.start()
        body = monitor_live.current_live_body()
        STORE.set_incidents_live(body)
        STORE.set_feed_ok(bool(monitor_live.feed_ok()))
        STORE.set_detector_version(int(body.get("detector_version") or 1))
    except Exception:
        log.info("monitor.live.start unavailable; empty incidents until ready")


async def _date_rollover_loop() -> None:
    """At Prague midnight, rebuild graph, presets and pool (openapi closure route)."""
    global _service_date
    while True:
        await asyncio.sleep(30)
        today = prague_today().isoformat()
        if _service_date is None:
            # Retry until L2 today_graph is importable (or GTFS appears on disk).
            if STORE.topology is None:
                try:
                    await asyncio.get_running_loop().run_in_executor(
                        None, _load_graph_and_pool
                    )
                except Exception:
                    log.debug("graph retry failed", exc_info=True)
            continue
        if today == _service_date:
            continue
        log.info("Prague date rollover %s -> %s", _service_date, today)
        try:
            await asyncio.get_running_loop().run_in_executor(
                None, _load_graph_and_pool
            )
        except Exception:
            log.exception("rollover graph rebuild failed")


def healthz_body() -> dict[str, Any]:
    """Memory-only; never waits on graph/poller/pool."""
    from api.build_job import sync_parent_build_flag

    sync_parent_build_flag()
    return {
        "build": STORE.build_state(),
        "feed_ok": bool(STORE.feed_ok),
    }
