"""Create / recreate the process-wide Snowdrift ComputePool (sim.pool.POOL)."""

from __future__ import annotations

import logging

log = logging.getLogger("api.pool")


def ensure_pool() -> object | None:
    """Assign sim.pool.POOL after today's graph is loaded. Returns the pool or None."""
    try:
        from sim import pool as sim_pool
    except Exception:
        log.exception("sim.pool unavailable")
        return None

    existing = getattr(sim_pool, "POOL", None)
    if existing is not None:
        try:
            existing.shutdown(wait=False)
        except Exception:
            log.exception("old pool shutdown failed")
        sim_pool.POOL = None

    try:
        pool = sim_pool.ComputePool(max_workers=2)
        sim_pool.POOL = pool
        log.info("ComputePool ready (2 workers)")
        return pool
    except Exception:
        log.exception("ComputePool create failed")
        sim_pool.POOL = None
        return None


def shutdown_pool() -> None:
    try:
        from sim import pool as sim_pool

        pool = getattr(sim_pool, "POOL", None)
        if pool is not None:
            pool.shutdown(wait=False)
            sim_pool.POOL = None
    except Exception:
        log.exception("pool shutdown failed")
