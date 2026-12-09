"""App lifespan: dirs, graph/presets, monitor.live.start, poller, pool."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import FastAPI

from api.build_job import reload_derived_into_store
from api.poller import start_poller, stop_poller
from api.stats_assemble import refresh_stats
from api.store import STORE, ensure_data_dirs, load_manifest_from_disk

log = logging.getLogger("api.lifecycle")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    ensure_data_dirs()
    STORE.set_manifest(load_manifest_from_disk())
    STORE.empty_incidents_refresh()
    reload_derived_into_store()
    refresh_stats()

    # Graph + pool in a worker thread so /healthz answers immediately.
    loop = asyncio.get_running_loop()
    graph_ready = asyncio.Event()

    async def _boot() -> None:
        try:
            await loop.run_in_executor(None, _load_graph_and_pool)
        except Exception:
            log.exception("graph/pool boot failed")
        finally:
            graph_ready.set()
        try:
            _start_monitor_live()
        except Exception:
            log.exception("monitor.live.start failed")
        # Poller starts only after today_graph returned (or failed).
        import os

        if os.environ.get("FAIRYLINES_DISABLE_POLLER") == "1":
            log.info("poller disabled by FAIRYLINES_DISABLE_POLLER")
        else:
            await start_poller()

    boot_task = asyncio.create_task(_boot(), name="api-boot")
    try:
        yield
    finally:
        await stop_poller()
        boot_task.cancel()
        try:
            await boot_task
        except asyncio.CancelledError:
            pass


def _load_graph_and_pool() -> None:
    try:
        import sim

        graph = sim.today_graph()
        STORE.set_topology(graph)
        try:
            presets = sim.resolve_presets(graph)
            from api.timeutil import prague_today

            STORE.set_presets(
                {
                    "service_date": prague_today().isoformat(),
                    "presets": presets,
                }
            )
        except Exception:
            log.exception("resolve_presets failed")
        # Pool created by sim after graph load when L3 is present
        try:
            from sim import pool as sim_pool  # type: ignore[attr-defined]

            if hasattr(sim_pool, "ensure_pool"):
                sim_pool.ensure_pool()
        except Exception:
            pass
        log.info("topology ready: %s edges", len((graph or {}).get("edges") or []))
    except Exception:
        log.exception("today_graph unavailable; topology stays not_ready")


def _start_monitor_live() -> None:
    try:
        from monitor import live as monitor_live  # type: ignore[attr-defined]

        monitor_live.start()
    except Exception:
        # Absent until L4
        pass


def healthz_body() -> dict[str, Any]:
    """Memory-only; never waits on graph/poller/pool."""
    from api.build_job import sync_parent_build_flag

    sync_parent_build_flag()
    return {
        "build": STORE.build_state(),
        "feed_ok": bool(STORE.feed_ok),
    }
