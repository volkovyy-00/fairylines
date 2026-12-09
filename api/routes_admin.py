"""Admin upload, build, Better Stack helpers."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request, Response

from api import config, headers
from api.auth import require_admin, require_upload
from api.build_job import after_upload, start_build
from api.responses import error_response
from api.store import STORE, ensure_data_dirs

router = APIRouter(tags=["admin"])

_LAKE_HOUR_RE = re.compile(
    r"^lake/(?:positions|stop_updates|alerts)/dt=\d{4}-\d{2}-\d{2}/h=\d{2}\.parquet$"
)
_GTFS_RE = re.compile(r"^gtfs/PID_GTFS_\d{4}-\d{2}-\d{2}\.zip$")


def _upload_allowed(path: str) -> bool:
    if ".." in path or path.startswith("/") or path.startswith("\\"):
        return False
    if path == "lake/manifest.json":
        return True
    if _GTFS_RE.match(path):
        return True
    if _LAKE_HOUR_RE.match(path):
        return True
    if path.startswith("lake/_stats/") and path.endswith(".parquet"):
        return True
    return False


def _safe_upload_path(path: str) -> Path | None:
    if not _upload_allowed(path):
        return None
    target = (config.data_dir() / path).resolve()
    root = config.data_dir().resolve()
    if root not in target.parents and target != root:
        return None
    return target


@router.put("/admin/upload/{path:path}", dependencies=[Depends(require_upload)])
async def put_upload(
    path: str,
    request: Request,
    x_content_sha256: Annotated[str, Header(alias="X-Content-SHA256")],
):
    if not re.fullmatch(r"[0-9a-f]{64}", x_content_sha256 or ""):
        return error_response(
            400,
            "bad_digest",
            "X-Content-SHA256 must be a 64-char lowercase hex sha256.",
        )
    target = _safe_upload_path(path)
    if target is None:
        return error_response(
            400,
            "bad_path",
            "Path is not on the upload allow-list.",
        )

    body = await request.body()
    if len(body) > config.BODY_LIMIT_BYTES:
        return error_response(
            413,
            "too_large",
            "The body is larger than 100 MB; nothing was stored.",
        )
    digest = hashlib.sha256(body).hexdigest()
    if digest != x_content_sha256:
        return error_response(
            400,
            "digest_mismatch",
            "Body sha256 does not match X-Content-SHA256.",
        )

    ensure_data_dirs()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_file():
        existing = target.read_bytes()
        if hashlib.sha256(existing).hexdigest() == digest:
            return Response(
                status_code=201,
                headers={"Cache-Control": headers.NO_STORE},
            )

    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_bytes(body)
    tmp.replace(target)
    after_upload(path)
    return Response(status_code=201, headers={"Cache-Control": headers.NO_STORE})


@router.post("/admin/build", dependencies=[Depends(require_admin)])
def post_build(redo: Annotated[str | None, Query()] = None):
    # CORE: redo is STRETCH (S0a); proposed answer is 400
    if redo is not None:
        return error_response(
            400,
            "redo_not_supported",
            "redo is STRETCH (S0a) and is not built in CORE.",
        )
    status, err = start_build()
    if status == 409 and err is not None:
        return error_response(409, err["error"], err["detail"])
    return Response(status_code=202, headers={"Cache-Control": headers.NO_STORE})


@router.post("/admin/incident/{jam_id:path}", dependencies=[Depends(require_admin)])
def post_incident(jam_id: str):
    try:
        from monitor.incidents import admin as bs_admin  # type: ignore[attr-defined]

        status, body = bs_admin.replay_post(jam_id)
    except Exception:
        return error_response(
            503,
            "not_ready",
            "Better Stack admin helpers are not loaded yet.",
        )
    if status >= 400:
        from fastapi.responses import JSONResponse

        return JSONResponse(
            status_code=status,
            content=body if isinstance(body, dict) else {"error": "error", "detail": str(body)},
            headers={"Cache-Control": headers.NO_STORE},
        )
    from api.responses import json_response

    return json_response(body, headers.NO_STORE, status=status)


@router.post("/admin/betterstack/pause", dependencies=[Depends(require_admin)])
def post_pause():
    try:
        from monitor.incidents import admin as bs_admin  # type: ignore[attr-defined]

        body = bs_admin.pause()
    except Exception:
        return error_response(
            503,
            "not_ready",
            "Better Stack admin helpers are not loaded yet.",
        )
    from api.responses import json_response

    return json_response(body, headers.NO_STORE)


@router.post("/admin/betterstack/resume", dependencies=[Depends(require_admin)])
def post_resume():
    try:
        from monitor.incidents import admin as bs_admin  # type: ignore[attr-defined]

        body = bs_admin.resume()
    except Exception:
        return error_response(
            503,
            "not_ready",
            "Better Stack admin helpers are not loaded yet.",
        )
    from api.responses import json_response

    return json_response(body, headers.NO_STORE)


@router.get("/admin/demo-candidates", dependencies=[Depends(require_admin)])
def get_demo_candidates():
    path = config.derived_dir() / "demo_candidates.json"
    if not path.is_file():
        return error_response(
            404,
            "not_found",
            "demo_candidates.json has not been built yet.",
        )
    import json

    from api.responses import json_response

    body = json.loads(path.read_text(encoding="utf-8"))
    return json_response(body, headers.NO_STORE)
