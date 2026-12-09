"""Fixtures for Better Stack writer tests (no network)."""

from __future__ import annotations

import json
import os
from typing import Any
from urllib.request import Request

import pytest

from monitor.incidents import client, state, writer


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    root = tmp_path / "data"
    (root / "derived" / "jams").mkdir(parents=True)
    monkeypatch.setenv("DATA_DIR", str(root))
    monkeypatch.setenv("BETTERSTACK_TOKEN", "test-token")
    monkeypatch.setenv("BETTERSTACK_REQUESTER_EMAIL", "demo@example.com")
    monkeypatch.setenv("BETTERSTACK_AUTOPOST", "true")
    monkeypatch.setenv("BETTERSTACK_DRY_RUN", "false")
    monkeypatch.setenv("BETTERSTACK_MIN_SEVERITY", "major")
    monkeypatch.setenv("BETTERSTACK_MAX_OPEN", "3")
    monkeypatch.setenv("BETTERSTACK_REHEARSAL", "false")
    monkeypatch.setenv("BETTERSTACK_INCIDENT_URL", "")
    monkeypatch.setenv("BETTERSTACK_TEST_STARTUP_GRACE_S", "0")
    monkeypatch.setenv("BETTERSTACK_TEST_STALE_POLL_S", "1e18")
    monkeypatch.setenv("BETTERSTACK_TEST_FORECAST_WAIT_S", "0")
    monkeypatch.setenv("BETTERSTACK_TEST_MIN_CALL_GAP_S", "0")
    state.reset_for_tests()
    writer.set_sync_mode(True)
    state.set_boot_ts(0.0)
    state.load()
    writer.start()
    yield root
    client.set_opener(None)
    state.reset_for_tests()


class FakeBS:
    """In-memory Better Stack stand-in."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, Any]] = []
        self._n = 0
        self.incidents: dict[str, dict[str, Any]] = {}
        self.fail_creates = 0
        self.create_status = 201
        self.resolve_status = 200

    def opener(self, req: Request):
        method = req.get_method()
        url = req.full_url
        body = None
        if req.data:
            body = json.loads(req.data.decode("utf-8"))
        self.calls.append((method, url, body))

        if method == "POST" and url.rstrip("/").endswith("/api/v6/incidents"):
            assert body is not None
            assert body.get("name")
            assert body.get("requester_email")
            assert body.get("call") is False
            assert body.get("sms") is False
            assert body.get("push") is False
            assert body.get("critical_alert") is False
            assert body.get("email") is False
            assert body.get("metadata", {}).get("Jam")
            assert body.get("metadata", {}).get("Mode")
            if "notify_subscribers" in body:
                assert body["notify_subscribers"] is False
            if self.fail_creates > 0:
                self.fail_creates -= 1
                raise_http = True
            else:
                raise_http = self.create_status >= 400
            if raise_http or self.create_status >= 400:
                from urllib.error import HTTPError
                from io import BytesIO

                err = HTTPError(
                    url,
                    self.create_status if self.create_status >= 400 else 500,
                    "fail",
                    hdrs=None,  # type: ignore[arg-type]
                    fp=BytesIO(b'{"errors":["boom"]}'),
                )
                raise err
            self._n += 1
            iid = str(1000 + self._n)
            jam = (body.get("metadata") or {}).get("Jam", [None])[0]
            rec = {
                "id": iid,
                "attributes": {
                    "status": "Started",
                    "started_at": "2026-12-09T12:00:00Z",
                    "name": body.get("name"),
                },
                "jam": jam,
            }
            self.incidents[iid] = rec
            return 201, json.dumps({"data": rec})

        if method == "POST" and "/resolve" in url:
            iid = url.split("/incidents/")[1].split("/resolve")[0]
            if self.resolve_status == 409:
                from urllib.error import HTTPError
                from io import BytesIO

                raise HTTPError(
                    url,
                    409,
                    "conflict",
                    hdrs=None,  # type: ignore[arg-type]
                    fp=BytesIO(b'The incident is already resolved, or it isn\'t confirmed yet.'),
                )
            if self.resolve_status == 404:
                from urllib.error import HTTPError
                from io import BytesIO

                raise HTTPError(
                    url,
                    404,
                    "missing",
                    hdrs=None,  # type: ignore[arg-type]
                    fp=BytesIO(b'{"errors":["not found"]}'),
                )
            if iid in self.incidents:
                self.incidents[iid]["attributes"]["status"] = "Resolved"
                self.incidents[iid]["attributes"]["resolved_at"] = "2026-12-09T12:10:00Z"
            return 200, json.dumps(
                {
                    "data": {
                        "id": iid,
                        "attributes": {
                            "status": "Resolved",
                            "resolved_at": "2026-12-09T12:10:00Z",
                        },
                    }
                }
            )

        if method == "GET" and "/api/v6/incidents" in url:
            # metadata[Jam]=
            jam = None
            if "metadata%5BJam%5D=" in url or "metadata[Jam]=" in url:
                from urllib.parse import unquote, urlparse, parse_qs

                qs = parse_qs(urlparse(url).query)
                jam = (qs.get("metadata[Jam]") or [None])[0]
            data = []
            for rec in self.incidents.values():
                if rec["attributes"].get("status") == "Resolved":
                    continue
                if jam is None or rec.get("jam") == jam:
                    data.append({"id": rec["id"], "attributes": rec["attributes"]})
            return 200, json.dumps({"data": data})

        if method == "DELETE":
            iid = url.rstrip("/").split("/")[-1]
            self.incidents.pop(iid, None)
            return 204, ""

        return 404, json.dumps({"errors": ["unknown"]})


@pytest.fixture
def fake_bs(data_dir):
    fake = FakeBS()
    client.set_opener(fake.opener)
    return fake


def write_jam(data_dir, jam: dict[str, Any]) -> str:
    jam_id = jam["jam_id"]
    path = data_dir / "derived" / "jams" / f"{jam_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(jam), encoding="utf-8")
    return jam_id


def sample_jam(
    jam_id: str,
    *,
    from_name: str = "SYN_A_NAME",
    to_name: str = "SYN_B_NAME",
    level: str = "major",
    n_queued: int = 2,
    lines: list[str] | None = None,
    mode: str = "live",
    forecasts: bool = True,
) -> dict[str, Any]:
    lines = lines or ["22"]
    jam_key = jam_id.split("@", 1)[0]
    frames = [
        {"plus_min": 0, "held": 1, "edges": [jam_key], "lines": lines, "queue_m": 35},
        {"plus_min": 10, "held": 3, "edges": [jam_key], "lines": lines, "queue_m": 70},
        {"plus_min": 20, "held": 4, "edges": [jam_key], "lines": lines, "queue_m": 100},
        {"plus_min": 30, "held": 5, "edges": [jam_key], "lines": lines, "queue_m": 120},
    ]
    return {
        "jam_id": jam_id,
        "jam_key": jam_key,
        "kind": None,
        "mode": mode,
        "detector_version": 1,
        "from_name": from_name,
        "to_name": to_name,
        "lat": 50.0,
        "lon": 14.0,
        "t_start": "2026-12-02T10:00:00+01:00",
        "t_detect": "2026-12-02T10:04:00+01:00",
        "t_clear": None,
        "severity": {"score": 12.0, "level": level},
        "part_of": None,
        "area": {"name": from_name, "jam_ids": [jam_id], "trams_n": n_queued + 1, "lines": lines},
        "transitions": [
            {"ts": "2026-12-02T10:04:00+01:00", "state": "INCIDENT", "signals": ["E1", "E2"]}
        ],
        "observed": [
            {
                "ts": "2026-12-02T10:04:00+01:00",
                "n_queued": n_queued,
                "vehicles": ["service-0-1", "service-0-2", "service-0-3"][: n_queued + 1],
                "lines": lines,
            }
        ],
        "forecasts": (
            [{"asof": "2026-12-02T10:04:00+01:00", "delay_source": "live", "frames": frames}]
            if forecasts
            else []
        ),
        "messages": [],
        "official": None,
        "betterstack": None,
    }


def owner_rec(
    jam_id: str,
    *,
    level: str = "major",
    cleared_ts: int | None = None,
    part_of: str | None = None,
    owner: bool = True,
    from_name: str = "SYN_A_NAME",
    to_name: str = "SYN_B_NAME",
    n_queued: int = 2,
) -> dict[str, Any]:
    jam_key = jam_id.split("@", 1)[0]
    return {
        "jam_key": jam_key,
        "level": level,
        "part_of": part_of,
        "owner": owner if part_of is None else False,
        "t_clear": None if cleared_ts is None else "2026-12-02T10:20:00+01:00",
        "cleared_ts": cleared_ts,
        "from_name": from_name,
        "to_name": to_name,
        "n_queued": n_queued,
        "lines": ["22"],
        "t_start": "2026-12-02T10:00:00+01:00",
        "t_detect": "2026-12-02T10:04:00+01:00",
    }
