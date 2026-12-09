"""Fairy Lines API entry (M0 skeleton). After M0, 7.6 owns this file."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI(title="Fairy Lines", docs_url=None, redoc_url=None)


@app.get("/healthz")
def healthz() -> JSONResponse:
    """Answers from memory only; never waits on graph, poller, or pool."""
    return JSONResponse(
        content={"build": "idle", "feed_ok": True},
        headers={"Cache-Control": "no-store"},
    )
