"""FastAPI mock: one schema-valid canned response per CORE GET that web/ calls."""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from urllib.parse import unquote

from fastapi import FastAPI, Response
from fastapi.responses import JSONResponse

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "fixtures"

CACHE = {
    "topology": "public, s-maxage=3600",
    "presets": "public, s-maxage=300",
    "live": "public, s-maxage=5, stale-while-revalidate=10",
    "incidents_live": "public, s-maxage=10",
    "incident_featured": "public, s-maxage=10",
    "anomalies_past": "public, s-maxage=3600",
    "closure": "public, s-maxage=300",
    "history": "public, s-maxage=60, stale-while-revalidate=60",
    "stats": "public, s-maxage=10",
    "chunk_past": "public, max-age=31536000, immutable",
    "healthz": "no-store",
}


def _json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def _gz(path: Path) -> bytes:
    return path.read_bytes()


def _meta() -> dict:
    return _json(FIX / "meta.json")  # type: ignore[return-value]


app = FastAPI(title="Fairy Lines mocks", docs_url=None, redoc_url=None)


def json_cached(body: object, cache: str) -> JSONResponse:
    return JSONResponse(content=body, headers={"Cache-Control": cache})


def gzip_cached(data: bytes, cache: str) -> Response:
    return Response(
        content=data,
        media_type="application/json",
        headers={
            "Cache-Control": cache,
            "Content-Encoding": "gzip",
        },
    )


@app.get("/healthz")
def healthz() -> JSONResponse:
    return json_cached({"build": "idle", "feed_ok": True}, CACHE["healthz"])


@app.get("/api/topology")
def topology() -> JSONResponse:
    return json_cached(_json(FIX / "api" / "topology.json"), CACHE["topology"])


@app.get("/api/presets")
def presets() -> JSONResponse:
    return json_cached(_json(FIX / "api" / "presets.json"), CACHE["presets"])


@app.get("/live/latest.json.gz")
def live_file() -> Response:
    return gzip_cached(_gz(FIX / "live" / "latest.json.gz"), CACHE["live"])


@app.get("/api/incidents/live")
def incidents_live() -> JSONResponse:
    return json_cached(_json(FIX / "api" / "incidents_live.json"), CACHE["incidents_live"])


@app.get("/api/incident/{jam_id:path}")
def incident(jam_id: str) -> JSONResponse:
    decoded = unquote(jam_id)
    path = FIX / "jams" / f"{decoded}.json"
    if not path.exists():
        return JSONResponse(
            {"error": "not_found", "detail": decoded},
            status_code=404,
            headers={"Cache-Control": "no-store"},
        )
    return json_cached(_json(path), CACHE["incident_featured"])


@app.get("/api/anomalies/{day}")
def anomalies(day: str) -> JSONResponse:
    body = _json(FIX / "api" / "anomalies_day.json")
    # Serve the fixture day for any requested day (one canned response).
    if isinstance(body, dict):
        body = {**body, "day": day}
    return json_cached(body, CACHE["anomalies_past"])


@app.get("/api/closure/now/{target:path}/{minutes}")
def closure_now(target: str, minutes: int) -> Response:
    # Redirect shape used by warm list; mock answers 302 to a fixed mark.
    enc = unquote(target).replace(">", "%3E").replace("@", "%40")
    dest = f"/api/closure/20261202T1000/{enc}/{minutes}"
    return Response(
        status_code=302,
        headers={
            "Location": dest,
            "Cache-Control": "public, s-maxage=10",
        },
    )


@app.get("/api/closure/{t}/{target:path}/{minutes}")
def closure(t: str, target: str, minutes: int) -> JSONResponse:
    body = _json(FIX / "api" / "closure.json")
    if isinstance(body, dict):
        body = {
            **body,
            "t": t,
            "target": unquote(target),
            "block_min": minutes,
        }
    return json_cached(body, CACHE["closure"])



@app.get("/api/history/index")
def history_index() -> Response:
    return gzip_cached(_gz(FIX / "history" / "index.json.gz"), CACHE["history"])


@app.get("/api/stats")
def stats() -> JSONResponse:
    return json_cached(_json(FIX / "api" / "stats.json"), CACHE["stats"])


@app.get("/chunks/v1/{day}/{hhmm}.json.gz")
def chunk(day: str, hhmm: str) -> Response:
    path = FIX / "chunks" / "v1" / day / f"{hhmm}.json.gz"
    if not path.exists():
        # Fall back to the first fixture chunk so one canned response always works.
        path = next((FIX / "chunks" / "v1").rglob("*.json.gz"))
    return gzip_cached(_gz(path), CACHE["chunk_past"])


@app.get("/manifest.json")
def manifest() -> JSONResponse:
    # Pass-through shape from samples for mock completeness.
    body = json.loads((ROOT / "samples" / "lake" / "manifest.json").read_text())
    return json_cached(body, "public, s-maxage=10")


def main() -> None:
    import uvicorn

    uvicorn.run("mocks.app:app", host="127.0.0.1", port=8099, reload=False)


if __name__ == "__main__":
    main()
