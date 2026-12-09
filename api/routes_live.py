"""GET /live/latest.json.gz and /api/incidents/live."""

from __future__ import annotations

from fastapi import APIRouter

from api import headers
from api.responses import gzip_json_response, json_response
from api.store import STORE

router = APIRouter(tags=["live"])


@router.get("/live/latest.json.gz")
@router.head("/live/latest.json.gz")
def get_live_file():
    return gzip_json_response(
        STORE.live_gz, headers.LIVE, already_gzipped=True
    )


@router.get("/api/incidents/live")
@router.head("/api/incidents/live")
def get_live_incidents():
    return json_response(STORE.incidents_live, headers.S10)
