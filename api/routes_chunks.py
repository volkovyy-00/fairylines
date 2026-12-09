"""GET /chunks/v1/{day}/{HHMM}.json.gz"""

from __future__ import annotations

import re

from fastapi import APIRouter

from api.chunks import chunk_cache_control
from api.responses import error_response, gzip_json_response
from api.store import STORE

router = APIRouter(tags=["rewinder"])

_DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_HHMM_RE = re.compile(r"^\d{4}$")


@router.api_route(
    "/chunks/v1/{day}/{filename}",
    methods=["GET", "HEAD"],
)
def get_chunk(day: str, filename: str):
    if not filename.endswith(".json.gz"):
        return error_response(404, "not_found", "No such chunk path.")
    # STRETCH hourly keyframes look like h13.json.gz — 404 in CORE
    if filename.startswith("h") and len(filename) == len("hHH.json.gz"):
        return error_response(404, "not_found", "Hourly keyframes are STRETCH (S1).")
    hhmm = filename[: -len(".json.gz")]
    if not _DAY_RE.match(day) or not _HHMM_RE.match(hhmm):
        return error_response(400, "bad_chunk", "day or HHMM is not valid.")
    minute = int(hhmm[2:])
    if minute % 5 != 0 or minute > 55:
        return error_response(400, "bad_chunk", "HHMM must be a 5-minute mark.")

    data = STORE.load_chunk_file(day, hhmm)
    if data is None:
        return error_response(404, "not_found", f"No chunk for {day}/{hhmm}.")
    return gzip_json_response(
        data, chunk_cache_control(day, hhmm), already_gzipped=True
    )
