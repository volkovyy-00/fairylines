"""Mock curl of every CORE GET web/ needs, with Cache-Control (kickoff §8 / 7.1)."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mocks.app import CACHE, app

ROOT = Path(__file__).resolve().parents[2]
META = json.loads((ROOT / "fixtures" / "meta.json").read_text())
JAM_ID = META["sample_jam_id"]
JAM_PATH = JAM_ID.replace(">", "%3E").replace("@", "%40")
EDGE = "U1040Z1P%3EU1045Z1P"


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(app)


def test_mock_core_gets(client: TestClient) -> None:
    checks = [
        ("/api/topology", CACHE["topology"], False),
        ("/api/presets", CACHE["presets"], False),
        ("/live/latest.json.gz", CACHE["live"], True),
        ("/api/incidents/live", CACHE["incidents_live"], False),
        (f"/api/incident/{JAM_PATH}", CACHE["incident_featured"], False),
        ("/api/anomalies/2026-12-02", CACHE["anomalies_past"], False),
        (f"/api/closure/20261202T1000/{EDGE}/30", CACHE["closure"], False),
        ("/api/history/index", CACHE["history"], True),
        ("/api/stats", CACHE["stats"], False),
        ("/chunks/v1/2026-12-02/1000.json.gz", CACHE["chunk_past"], True),
        ("/manifest.json", "public, s-maxage=10", False),
        ("/healthz", CACHE["healthz"], False),
    ]
    for path, cache, is_gz in checks:
        r = client.get(path)
        assert r.status_code == 200, path
        assert r.headers.get("cache-control") == cache, path
        if is_gz:
            # TestClient may keep Content-Encoding while decoding the body.
            try:
                payload = gzip.decompress(r.content)
            except gzip.BadGzipFile:
                payload = r.content
            json.loads(payload)
            assert (r.headers.get("content-encoding") or "").lower() == "gzip", path
        else:
            assert r.json() is not None


def test_closure_now_redirect(client: TestClient) -> None:
    r = client.get(f"/api/closure/now/{EDGE}/30", follow_redirects=False)
    assert r.status_code == 302
    assert r.headers.get("cache-control") == "public, s-maxage=10"
    assert "Location" in r.headers or "location" in r.headers
