"""Route Cache-Control + auth + jam_id encoding evidence."""

from __future__ import annotations

import gzip
import hashlib
import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


def _cc(resp) -> str:
    return resp.headers.get("cache-control", "")


def test_healthz_no_store_and_fast(client: TestClient):
    t0 = time.perf_counter()
    r = client.get("/healthz")
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert r.status_code == 200
    assert _cc(r) == "no-store"
    body = r.json()
    assert body["build"] in {"idle", "running", "interrupted"}
    assert "feed_ok" in body
    assert elapsed_ms < 100


def test_live_file_cache_and_gzip(client: TestClient):
    r = client.get("/live/latest.json.gz")
    assert r.status_code == 200
    assert _cc(r) == "public, s-maxage=5, stale-while-revalidate=10"
    assert r.headers.get("content-encoding") == "gzip"
    assert r.headers.get("content-type", "").startswith("application/json")
    # httpx TestClient may auto-decompress; accept either wire or decoded body
    try:
        body = json.loads(gzip.decompress(r.content))
    except (OSError, gzip.BadGzipFile, json.JSONDecodeError):
        body = r.json()
    assert body["fields"][0] == "vehicle_id"
    assert body["mode"] in {"LIVE", "REPLAY"}


def test_incidents_live_empty_until_l4(client: TestClient):
    r = client.get("/api/incidents/live")
    assert r.status_code == 200
    assert _cc(r) == "public, s-maxage=10"
    body = r.json()
    assert body["jams"] == []
    assert body["watch"] == []
    assert body["tram_flags"] == []
    assert body["bus_stalled"] == []


def test_stats_and_manifest_and_presets_topology(client: TestClient):
    r = client.get("/api/stats")
    assert r.status_code == 200
    assert _cc(r) == "public, s-maxage=10"
    assert "build" in r.json()

    r = client.get("/manifest.json")
    assert r.status_code == 404
    assert _cc(r) == "no-store"

    r = client.get("/api/topology")
    assert r.status_code == 503
    assert _cc(r) == "no-store"
    assert r.json()["error"] == "not_ready"

    r = client.get("/api/presets")
    assert r.status_code == 503
    assert _cc(r) == "no-store"


def test_jam_id_percent_encoding(client: TestClient):
    # > as %3E, @ as %40 — FastAPI decodes once
    jam = "U1Z1P>U2Z1P@20261209T124500Z"
    encoded = "U1Z1P%3EU2Z1P%4020261209T124500Z"
    r = client.get(f"/api/incident/{encoded}")
    assert r.status_code == 404
    assert _cc(r) == "no-store"
    # path reached the jam handler (not 400 bad_jam_id)
    assert r.json()["error"] == "not_found"


def test_upload_requires_token_and_stores(client: TestClient, api_env: Path):
    r = client.put("/admin/upload/lake/manifest.json", content=b"{}")
    assert r.status_code == 401
    assert _cc(r) == "no-store"

    body = b'{"first_ts":null,"last_ts":null,"snapshots":0}'
    digest = hashlib.sha256(body).hexdigest()
    r = client.put(
        "/admin/upload/lake/manifest.json",
        content=body,
        headers={
            "Authorization": "Bearer pytest-upload-fixture",  # pragma: allowlist secret
            "X-Content-SHA256": digest,
        },
    )
    assert r.status_code == 201
    assert _cc(r) == "no-store"
    assert (api_env / "lake" / "manifest.json").is_file()

    r = client.get("/manifest.json")
    assert r.status_code == 200
    assert _cc(r) == "public, s-maxage=10"


def test_build_requires_admin(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    r = client.post("/admin/build")
    assert r.status_code == 401
    assert _cc(r) == "no-store"

    monkeypatch.setattr(
        "api.routes_admin.start_build", lambda: (202, None)
    )
    r = client.post(
        "/admin/build",
        headers={"Authorization": "Bearer pytest-admin-fixture"},  # pragma: allowlist secret
    )
    assert r.status_code == 202
    assert _cc(r) == "no-store"


def test_history_index_missing(client: TestClient):
    r = client.get("/api/history/index")
    assert r.status_code == 404
    assert _cc(r) == "no-store"


def test_chunk_missing_no_store(client: TestClient):
    r = client.get("/chunks/v1/2026-12-02/0800.json.gz")
    assert r.status_code == 404
    assert _cc(r) == "no-store"


def test_decode_sample_feed():
    from api.decode import decode_pid_feed

    raw_path = Path("samples/raw/2026-12-02/08/1796198402_pid_feed.pb.gz")
    raw = gzip.open(raw_path, "rb").read()
    rows, delays, header_ts = decode_pid_feed(raw, snapshot_ts=1796198402)
    assert header_ts > 0
    assert any(r["vehicle_id"].startswith("service-0-") for r in rows)
    assert isinstance(delays, dict)
