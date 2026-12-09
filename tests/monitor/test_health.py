"""feed_health unit tests."""

from monitor.health import feed_health


def test_feed_health_min_trams_fails():
    rows = [
        {"vehicle_id": f"service-0-{i}", "vehicle_ts": 1000}
        for i in range(10)
    ]
    out = feed_health(True, 1000, 1000, 1000, rows)
    assert out["feed_ok"] is False
    assert "min_trams" in out["failed"]
    assert out["trams_n"] == 10


def test_feed_health_ok_with_enough_fresh_trams():
    rows = [
        {"vehicle_id": f"service-0-{i}", "vehicle_ts": 1000}
        for i in range(60)
    ]
    out = feed_health(True, 1000, 995, 1000, rows)
    assert out["feed_ok"] is True
    assert out["failed"] == []
    assert out["trams_n"] == 60
    assert out["tram_fresh_pct"] == 100.0


def test_feed_health_http_fail():
    rows = [
        {"vehicle_id": f"service-0-{i}", "vehicle_ts": 1000}
        for i in range(60)
    ]
    out = feed_health(False, 1000, 995, 1000, rows)
    assert out["feed_ok"] is False
    assert "last_poll_http_ok" in out["failed"]
