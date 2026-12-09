"""topology, presets, stats, manifest (healthz stays in main.py)."""

from __future__ import annotations

from fastapi import APIRouter

from api import headers
from api.build_job import sync_parent_build_flag
from api.responses import error_response, json_response
from api.stats_assemble import refresh_stats
from api.store import STORE

router = APIRouter(tags=["meta"])


@router.get("/api/topology")
@router.head("/api/topology")
def get_topology():
    graph = STORE.topology
    if graph is None:
        return error_response(
            503,
            "not_ready",
            "Today's segment graph is still being built; try again in a few seconds.",
        )
    return json_response(graph, headers.TOPOLOGY)


@router.get("/api/presets")
@router.head("/api/presets")
def get_presets():
    body = STORE.presets
    if body is None:
        return error_response(
            503,
            "not_ready",
            "Today's segment graph is still being built; try again in a few seconds.",
        )
    return json_response(body, headers.PRESETS)


@router.get("/api/stats")
@router.head("/api/stats")
def get_stats():
    sync_parent_build_flag()
    body = refresh_stats()
    return json_response(body, headers.S10)


@router.get("/manifest.json")
@router.head("/manifest.json")
def get_manifest():
    if STORE.manifest is None:
        return error_response(
            404,
            "not_found",
            "No lake manifest has been uploaded yet.",
        )
    return json_response(STORE.manifest, headers.S10)
