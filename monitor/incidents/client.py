"""HTTP client for Better Stack Incidents API (betterstack.md §2)."""

from __future__ import annotations

import json
import time
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from monitor.incidents import config, state

# Injectable for tests.
_opener: Callable[..., Any] | None = None


def set_opener(fn: Callable[..., Any] | None) -> None:
    global _opener
    _opener = fn


def _wait_gap(cfg: dict[str, Any]) -> None:
    gap = float(cfg["min_call_gap_s"])
    if gap <= 0:
        return
    last = state.last_call_ts()
    if last <= 0:
        return
    delay = gap - (time.time() - last)
    if delay > 0:
        time.sleep(delay)


def _headers(cfg: dict[str, Any]) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {cfg['token']}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def _url(path: str, cfg: dict[str, Any], query: dict[str, str] | None = None) -> str:
    q = dict(query or {})
    if cfg.get("team_id"):
        q["team_id"] = cfg["team_id"]
    base = config.HOST + path
    if q:
        return base + "?" + urlencode(q)
    return base


def _request(
    method: str,
    path: str,
    *,
    body: dict[str, Any] | None = None,
    query: dict[str, str] | None = None,
) -> tuple[int, dict[str, Any] | None, str]:
    """Return (http_status, parsed_json_or_None, raw_text)."""
    cfg = config.settings()
    _wait_gap(cfg)
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = Request(
        _url(path, cfg, query),
        data=data,
        headers=_headers(cfg),
        method=method,
    )
    opener = _opener
    try:
        if opener is not None:
            status, raw = opener(req)
            text = raw if isinstance(raw, str) else raw.decode("utf-8", errors="replace")
        else:
            with urlopen(req, timeout=30) as resp:
                status = getattr(resp, "status", 200)
                text = resp.read().decode("utf-8", errors="replace")
    except HTTPError as e:
        status = e.code
        try:
            text = e.read().decode("utf-8", errors="replace")
        except Exception:
            text = str(e)
    except URLError as e:
        state.set_last_call_ts(time.time())
        return 0, None, str(e.reason if hasattr(e, "reason") else e)
    except Exception as e:
        state.set_last_call_ts(time.time())
        return 0, None, str(e)

    state.set_last_call_ts(time.time())
    parsed: dict[str, Any] | None
    if not text:
        parsed = {}
    else:
        try:
            obj = json.loads(text)
            parsed = obj if isinstance(obj, dict) else {"data": obj}
        except json.JSONDecodeError:
            parsed = {"raw": text}
    return status, parsed, text


def create_incident(payload: dict[str, Any]) -> tuple[int, dict[str, Any] | None, str]:
    # Enforce paging hard-offs even if a caller mutates the payload.
    body = dict(payload)
    body.update(config.PAGING_FALSE)
    return _request("POST", "/api/v6/incidents", body=body)


def resolve_incident(
    incident_id: str, *, resolved_by: str = "Fairy Lines detector"
) -> tuple[int, dict[str, Any] | None, str]:
    path = f"/api/v6/incidents/{quote(incident_id, safe='')}/resolve"
    return _request("POST", path, body={"resolved_by": resolved_by})


def lookup_open_by_jam(jam_id: str) -> tuple[int, list[dict[str, Any]], str]:
    status, body, text = _request(
        "GET",
        "/api/v6/incidents",
        query={"resolved": "false", "metadata[Jam]": jam_id},
    )
    data = []
    if isinstance(body, dict):
        raw = body.get("data")
        if isinstance(raw, list):
            data = [x for x in raw if isinstance(x, dict)]
    return status, data, text


def delete_incident(incident_id: str) -> tuple[int, dict[str, Any] | None, str]:
    path = f"/api/v6/incidents/{quote(incident_id, safe='')}"
    return _request("DELETE", path)
