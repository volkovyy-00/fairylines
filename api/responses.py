"""JSON / gzip response helpers with exact Cache-Control."""

from __future__ import annotations

import gzip
import json
from typing import Any

from fastapi import Response
from fastapi.responses import JSONResponse

from api import headers


def error_body(code: str, detail: str) -> dict[str, str]:
    return {"error": code, "detail": detail}


def error_response(
    status: int,
    code: str,
    detail: str,
    *,
    retry_after: int | None = None,
) -> JSONResponse:
    hdrs: dict[str, str] = {"Cache-Control": headers.NO_STORE}
    if retry_after is not None:
        hdrs["Retry-After"] = str(retry_after)
    return JSONResponse(
        status_code=status,
        content=error_body(code, detail),
        headers=hdrs,
    )


def json_response(body: Any, cache_control: str, status: int = 200) -> Response:
    raw = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return Response(
        content=raw,
        status_code=status,
        media_type="application/json",
        headers={"Cache-Control": cache_control},
    )


def gzip_json_response(
    body: Any | bytes,
    cache_control: str,
    status: int = 200,
    *,
    already_gzipped: bool = False,
) -> Response:
    if already_gzipped:
        assert isinstance(body, (bytes, bytearray))
        payload = bytes(body)
    else:
        raw = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode(
            "utf-8"
        )
        payload = gzip.compress(raw, compresslevel=6)
    return Response(
        content=payload,
        status_code=status,
        media_type="application/json",
        headers={
            "Cache-Control": cache_control,
            "Content-Encoding": "gzip",
        },
    )


def dumps_gzip(body: Any) -> bytes:
    raw = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return gzip.compress(raw, compresslevel=6)
