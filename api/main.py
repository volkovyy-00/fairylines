"""Fairy Lines API — FastAPI app, /healthz, router mounting (7.6)."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from api import headers
from api.errors import ApiError
from api.lifecycle import healthz_body, lifespan
from api.responses import error_body
from api.routes_admin import router as admin_router
from api.routes_chunks import router as chunks_router
from api.routes_closure import router as closure_router
from api.routes_jams import router as jams_router
from api.routes_live import router as live_router
from api.routes_meta import router as meta_router

app = FastAPI(
    title="Fairy Lines",
    docs_url=None,
    redoc_url=None,
    lifespan=lifespan,
)

app.include_router(live_router)
app.include_router(meta_router)
app.include_router(jams_router)
app.include_router(chunks_router)
app.include_router(closure_router)
app.include_router(admin_router)


@app.get("/healthz")
@app.head("/healthz")
def healthz() -> JSONResponse:
    """Answers from memory only; never waits on graph, poller, or pool."""
    return JSONResponse(
        content=healthz_body(),
        headers={"Cache-Control": headers.NO_STORE},
    )


@app.exception_handler(ApiError)
async def api_error_handler(_request: Request, exc: ApiError) -> JSONResponse:
    hdrs = {"Cache-Control": headers.NO_STORE}
    if exc.retry_after is not None:
        hdrs["Retry-After"] = str(exc.retry_after)
    return JSONResponse(
        status_code=exc.status_code,
        content=error_body(exc.code, exc.detail_text),
        headers=hdrs,
    )


@app.exception_handler(RequestValidationError)
async def validation_handler(
    _request: Request, _exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content=error_body("bad_request", "Invalid request."),
        headers={"Cache-Control": headers.NO_STORE},
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    _request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    code = "not_found" if exc.status_code == 404 else "error"
    detail = exc.detail if isinstance(exc.detail, str) else "Request failed."
    return JSONResponse(
        status_code=exc.status_code,
        content=error_body(code, detail),
        headers={"Cache-Control": headers.NO_STORE},
    )
