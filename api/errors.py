"""API error type that serializes to openapi Error without FastAPI detail wrapping."""

from __future__ import annotations


class ApiError(Exception):
    def __init__(self, status_code: int, code: str, detail: str, *, retry_after: int | None = None):
        self.status_code = status_code
        self.code = code
        self.detail_text = detail
        self.retry_after = retry_after
        super().__init__(detail)
