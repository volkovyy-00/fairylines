"""Integration with L4 monitor.live (now on main)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_monitor_live_seeds_incidents(client: TestClient):
    from monitor import live as monitor_live

    monitor_live.start()
    monitor_live.on_poll([], 1_700_000_000, False, 1_700_000_000, {})
    body = monitor_live.current_live_body()
    assert "jams" in body
    assert body["watch"] == []
    assert body["detector_version"] >= 1

    # API store refresh path used by the poller
    from api.poller import _refresh_incidents_from_monitor
    from api.store import STORE

    _refresh_incidents_from_monitor()
    assert STORE.incidents_live["detector_version"] == body["detector_version"]

    r = client.get("/api/incidents/live")
    assert r.status_code == 200
    assert r.headers.get("cache-control") == "public, s-maxage=10"
    assert r.json()["watch"] == []


def test_betterstack_stats_block_in_stats(client: TestClient):
    r = client.get("/api/stats")
    assert r.status_code == 200
    bs = r.json()["betterstack"]
    assert set(bs) >= {"autopost", "dry_run", "paused", "open_n", "breaker_tripped"}
