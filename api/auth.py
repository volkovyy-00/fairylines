"""Bearer checks with compare_digest. Never log token values."""

from __future__ import annotations

import hmac
from typing import Annotated

from fastapi import Depends, Header, Request

from api import config
from api.errors import ApiError


def _check(expected: str, provided: str | None) -> bool:
    if not expected or provided is None:
        return False
    return hmac.compare_digest(expected.encode("utf-8"), provided.encode("utf-8"))


def _bearer(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1]


def require_admin(
    authorization: Annotated[str | None, Header()] = None,
) -> None:
    token = _bearer(authorization)
    if not _check(config.admin_token(), token):
        raise ApiError(401, "unauthorized", "Admin token required.")


def require_upload(
    authorization: Annotated[str | None, Header()] = None,
) -> None:
    token = _bearer(authorization)
    if not _check(config.upload_token(), token):
        raise ApiError(401, "unauthorized", "Upload token required.")


def client_ip(request: Request) -> str:
    """Per-IP key: CF-Connecting-IP (placeholder-checks.md PASS)."""
    ip = request.headers.get(config.IP_HEADER)
    if ip:
        return ip.strip()
    if request.client:
        return request.client.host
    return "unknown"


def is_admin_request(request: Request) -> bool:
    token = _bearer(request.headers.get("authorization"))
    return _check(config.admin_token(), token)


AdminDep = Annotated[None, Depends(require_admin)]
UploadDep = Annotated[None, Depends(require_upload)]
