"""GET /api/closure/{t}/{target}/{minutes} with 300/min limit and LRU."""

from __future__ import annotations

import logging
import re
import threading
from typing import Any
from urllib.parse import quote

from cachetools import LRUCache
from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from api import headers
from api.auth import client_ip, is_admin_request
from api.poller import latest_delays
from api.responses import error_response, gzip_json_response
from api.timeutil import current_mark, first_mark_of_day, parse_mark, prague_today

log = logging.getLogger("api.closure")

router = APIRouter(tags=["closure"])

_MINUTES = {10, 20, 30, 60}
_EDGE_RE = re.compile(r"^[^>@/:]+>[^>@/:]+$")
_AREA_RE = re.compile(r"^area:[^>@/:]+$")
_MARK_RE = re.compile(r"^\d{8}T\d{4}$")

_closure_lru: LRUCache[str, bytes] = LRUCache(maxsize=64)
_inflight: dict[str, threading.Event] = {}
_inflight_lock = threading.Lock()
_rate: dict[str, list[float]] = {}
_rate_lock = threading.Lock()


def _rate_ok(ip: str) -> bool:
    import time

    now = time.time()
    with _rate_lock:
        bucket = _rate.setdefault(ip, [])
        bucket[:] = [t for t in bucket if now - t < 60.0]
        if len(bucket) >= 300:
            return False
        bucket.append(now)
        return True


@router.get("/api/closure/{t}/{target:path}/{minutes}")
@router.head("/api/closure/{t}/{target:path}/{minutes}")
def get_closure(t: str, target: str, minutes: int, request: Request):
    if not is_admin_request(request):
        if not _rate_ok(client_ip(request)):
            return error_response(
                429,
                "rate_limited",
                "Too many closure requests; try again shortly.",
                retry_after=2,
            )

    if minutes not in _MINUTES:
        return error_response(
            400,
            "bad_minutes",
            "minutes must be one of 10, 20, 30, 60.",
        )

    if t == "now":
        mark = current_mark()
        # Encode > as %3E in Location
        loc = f"/api/closure/{mark}/{quote(target, safe=':')}/{minutes}"
        return RedirectResponse(
            url=loc,
            status_code=302,
            headers={"Cache-Control": headers.S10},
        )

    if not _MARK_RE.match(t):
        return error_response(
            400,
            "t_out_of_range",
            "t must be now or a Prague YYYYMMDDTHHMM mark.",
        )

    today = prague_today()
    first = first_mark_of_day(today)
    cur = current_mark()
    if t < first or t > cur:
        return error_response(
            400,
            "t_out_of_range",
            "t is outside today's valid mark range.",
        )

    if not (_EDGE_RE.match(target) or _AREA_RE.match(target)):
        return error_response(
            400,
            "bad_target",
            "target must be an edge key or area:{stop_id}.",
        )

    # Validate against today's graph when available
    graph = None
    try:
        from api.store import STORE

        graph = STORE.topology
    except Exception:
        pass
    if graph is not None and not _target_in_graph(target, graph):
        return error_response(
            400,
            "bad_target",
            "target is not in today's segment graph.",
        )

    use_delays = t == cur
    delays = latest_delays() if use_delays else {}
    engine_version = 1
    try:
        import sim

        engine_version = int(sim.ENGINE_VERSION)
    except Exception:
        pass

    cache_key = _cache_key(today.isoformat(), t, target, minutes, engine_version, graph)
    cached = _closure_lru.get(cache_key)
    if cached is not None:
        return gzip_json_response(
            cached,
            headers.S30 if t == cur else headers.S300,
            already_gzipped=True,
        )

    # single-flight
    with _inflight_lock:
        ev = _inflight.get(cache_key)
        if ev is None:
            ev = threading.Event()
            _inflight[cache_key] = ev
            leader = True
        else:
            leader = False

    if not leader:
        ev.wait(timeout=10)
        cached = _closure_lru.get(cache_key)
        if cached is not None:
            return gzip_json_response(
                cached,
                headers.S30 if t == cur else headers.S300,
                already_gzipped=True,
            )
        return error_response(
            503,
            "busy",
            "Two closures are computing; try again in a few seconds.",
            retry_after=2,
        )

    try:
        gz = _compute_closure(t, target, minutes, delays if use_delays else None)
        if gz is None:
            return error_response(
                503,
                "busy",
                "Two closures are computing; try again in a few seconds.",
                retry_after=2,
            )
        _closure_lru[cache_key] = gz
        return gzip_json_response(
            gz,
            headers.S30 if t == cur else headers.S300,
            already_gzipped=True,
        )
    finally:
        with _inflight_lock:
            _inflight.pop(cache_key, None)
        ev.set()


def _target_in_graph(target: str, graph: dict[str, Any]) -> bool:
    if target.startswith("area:"):
        return any(
            s.get("area_key") == target for s in graph.get("stops") or []
        )
    return any(e.get("id") == target for e in graph.get("edges") or [])


def _expanded_edges(target: str, graph: dict[str, Any] | None) -> list[str]:
    if graph is None:
        return [target] if ">" in target else []
    if target.startswith("area:"):
        platforms = {
            s["id"] for s in graph.get("stops") or [] if s.get("area_key") == target
        }
        edges = [
            e["id"]
            for e in graph.get("edges") or []
            if e.get("from") in platforms
        ]
        return sorted(edges)
    return [target]


def _cache_key(
    service_date: str,
    t: str,
    target: str,
    minutes: int,
    engine_version: int,
    graph: dict[str, Any] | None,
) -> str:
    edges = ",".join(_expanded_edges(target, graph))
    return f"{service_date}|{t}|{edges}|{minutes}|{engine_version}"


def _compute_closure(
    t: str, target: str, minutes: int, delays: dict[str, int] | None
) -> bytes | None:
    try:
        import sim
        from sim import pool as sim_pool  # type: ignore[attr-defined]
    except Exception:
        # Engine not ready: return a minimal honest failure as busy/not_ready
        log.warning("sim.closure unavailable")
        return None

    pool = getattr(sim, "POOL", None) or getattr(sim_pool, "POOL", None)
    if pool is None:
        # Direct call when pool not yet created
        try:
            return sim.closure_gz(t, target, minutes, delays)
        except Exception:
            log.exception("closure_gz failed")
            return None

    fut = pool.submit_visitor(sim.closure_gz, t, target, minutes, delays)
    if fut is None:
        return None
    try:
        return fut.result(timeout=30)
    except Exception:
        log.exception("closure pool job failed")
        return None
