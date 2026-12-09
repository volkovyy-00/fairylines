"""Queued Better Stack writer (contracts/module-interfaces.md; betterstack.md)."""

from __future__ import annotations

import json
import os
import queue
import threading
import time
from typing import Any

from monitor.incidents import client, config, jam_io, payload, state

_q: queue.Queue[tuple[list[dict], dict, int, bool]] = queue.Queue()
_worker: threading.Thread | None = None
_started = False
_sync_mode = False  # tests: process ticks on the calling thread via drain()


def set_sync_mode(value: bool) -> None:
    global _sync_mode
    _sync_mode = value


def start() -> None:
    """Start the one writer task; run orphan sweep. Called by monitor.live.start()."""
    global _worker, _started
    state.load()
    if state.boot_ts() is None:
        state.set_boot_ts(time.time())
    _orphan_sweep()
    if _sync_mode:
        _started = True
        return
    if _worker is not None and _worker.is_alive():
        _started = True
        return

    def _run() -> None:
        while True:
            item = _q.get()
            if item is None:  # type: ignore[comparison-overlap]
                break
            events, jams, snapshot_ts, feed_ok = item
            try:
                process_tick(events, jams, snapshot_ts, feed_ok)
            except Exception:
                pass
            finally:
                _q.task_done()

    _worker = threading.Thread(target=_run, name="betterstack-writer", daemon=True)
    _worker.start()
    _started = True


def on_tick(
    events: list[dict], jams: dict, snapshot_ts: int, feed_ok: bool
) -> None:
    """put_nowait on the writer queue; never blocks."""
    if not _started:
        start()
    try:
        _q.put_nowait((list(events), dict(jams), int(snapshot_ts), bool(feed_ok)))
    except queue.Full:
        return
    if _sync_mode:
        drain()


def drain(timeout: float = 5.0) -> None:
    """Process queued ticks synchronously (tests)."""
    deadline = time.time() + timeout
    while True:
        try:
            remaining = max(0.0, deadline - time.time())
            item = _q.get(timeout=remaining if remaining > 0 else 0.01)
        except queue.Empty:
            return
        events, jams, snapshot_ts, feed_ok = item
        try:
            process_tick(events, jams, snapshot_ts, feed_ok)
        finally:
            _q.task_done()
        if _q.empty():
            return


def process_tick(
    events: list[dict], jams: dict, snapshot_ts: int, feed_ok: bool
) -> None:
    """Core tick logic (betterstack.md §5, §7, §8)."""
    cfg = config.settings()
    # Resolve due owners first (replay entries ignored by tick resolve).
    if feed_ok:
        _resolve_due(jams, snapshot_ts, cfg)

    # Candidate owners: open jam, part_of null, owner mark; no final state, or suppressed retry.
    for jam_id, rec in list(jams.items()):
        if not isinstance(rec, dict):
            continue
        if rec.get("part_of"):
            continue
        if not rec.get("owner"):
            continue
        # Create / suppressed retry only while the owner jam is still open.
        if rec.get("cleared_ts") is not None:
            continue
        entry = state.get(jam_id)
        if entry is not None and entry.get("state") in (
            "pending",
            "open",
            "resolved",
            "failed",
            "dry_run",
        ):
            continue
        # No entry, or suppressed → try create (guards may suppress again).
        _try_create(jam_id, rec, snapshot_ts, feed_ok, cfg, mode="live")


def _try_create(
    jam_id: str,
    rec: dict[str, Any],
    snapshot_ts: int,
    feed_ok: bool,
    cfg: dict[str, Any],
    *,
    mode: str,
    skip_autopost: bool = False,
    jam_file: dict[str, Any] | None = None,
    persist_state: bool = True,
    patch_jam: bool = True,
) -> dict[str, Any]:
    """Run guards then create (or dry_run / suppressed). Returns the state entry."""
    # §7 step 1: AUTOPOST (replay skips)
    if mode == "live" and not skip_autopost and not cfg["autopost"]:
        return {}

    reason = _guard_reason(snapshot_ts, feed_ok, cfg, mode=mode)
    if reason:
        entry = _blank_entry(mode, state_="suppressed", reason=reason)
        if persist_state:
            state.put(jam_id, entry)
            _publish_result(jam_id, entry, snapshot_ts)
        return entry

    jam = jam_file or jam_io.read_jam(jam_id) or _jam_from_rec(jam_id, rec)
    jam = _wait_forecast(jam_id, jam, cfg)

    create_body = payload.build_create_payload(jam, mode=mode, cfg=cfg)

    if cfg["dry_run"]:
        entry = _blank_entry(mode, state_="dry_run")
        entry["responses"] = []
        if persist_state:
            state.put(jam_id, entry)
        if patch_jam:
            _write_jam_card(
                jam_id,
                jam,
                kind="dry_run",
                sent=False,
                create_body=create_body,
                betterstack={
                    "incident_id": None,
                    "url": None,
                    "status": "DRY_RUN",
                    "created_at": state.utc_now_iso(),
                    "resolved_at": None,
                    "http": 0,
                    "error": "DRY RUN, not sent",
                },
            )
            _publish_result(jam_id, entry, snapshot_ts)
        return entry

    # pending then call
    pending = _blank_entry(mode, state_="pending")
    if persist_state:
        state.put(jam_id, pending)

    http, body, text = client.create_incident(create_body)
    at = state.utc_now_iso()
    responses = [{"at": at, "call": "create", "http": http, "body": body or {"raw": text}}]

    if http == 201:
        iid = payload.extract_incident_id(body)
        created_at = payload.extract_attr_time(body, "started_at") or payload.extract_attr_time(
            body, "created_at"
        ) or at
        status_s = payload.extract_status(body, "Started")
        entry = {
            "state": "open",
            "mode": mode,
            "incident_id": iid,
            "created_at": created_at,
            "resolved_at": None,
            "responses": responses,
            "last_error": None,
            "reason": None,
        }
        state.record_create()
        if persist_state:
            state.put(jam_id, entry)
        if patch_jam:
            _write_jam_card(
                jam_id,
                jam,
                kind="betterstack",
                sent=True,
                create_body=create_body,
                betterstack={
                    "incident_id": iid,
                    "url": payload.incident_url(iid, mode=mode, cfg=cfg),
                    "status": status_s,
                    "created_at": created_at,
                    "resolved_at": None,
                    "http": http,
                    "error": None,
                },
            )
            _publish_result(jam_id, entry, snapshot_ts)
        return entry

    # timeout / 5xx: lookup before treating as failed (betterstack.md §7 step 8)
    if http in (0, 408, 504) or http >= 500:
        if http >= 500:
            state.record_create()  # sent create that failed with 5xx counts
        look_http, found, look_text = client.lookup_open_by_jam(jam_id)
        responses.append(
            {
                "at": state.utc_now_iso(),
                "call": "create",
                "http": look_http,
                "body": {"lookup": found, "raw": look_text},
            }
        )
        if found:
            iid = str(found[0].get("id") or "")
            entry = {
                "state": "open",
                "mode": mode,
                "incident_id": iid or None,
                "created_at": at,
                "resolved_at": None,
                "responses": responses,
                "last_error": None,
                "reason": None,
            }
            if persist_state:
                state.put(jam_id, entry)
            if patch_jam:
                _write_jam_card(
                    jam_id,
                    jam,
                    kind="betterstack",
                    sent=True,
                    create_body=create_body,
                    betterstack={
                        "incident_id": iid or None,
                        "url": payload.incident_url(iid or None, mode=mode, cfg=cfg),
                        "status": "Started",
                        "created_at": at,
                        "resolved_at": None,
                        "http": 201,
                        "error": None,
                    },
                )
            return entry

    # hard fail (4xx other than handled paths, or 5xx with no lookup hit)
    entry = {
        "state": "failed",
        "mode": mode,
        "incident_id": None,
        "created_at": None,
        "resolved_at": None,
        "responses": responses,
        "last_error": text or f"HTTP {http}",
        "reason": None,
    }
    if persist_state:
        state.put(jam_id, entry)
    if patch_jam:
        _write_jam_card(
            jam_id,
            jam,
            kind="failed",
            sent=False,
            create_body=create_body,
            betterstack={
                "incident_id": None,
                "url": None,
                "status": "failed",
                "created_at": at,
                "resolved_at": None,
                "http": http,
                "error": f"Better Stack call failed: HTTP {http}"
                + (f" {text}" if text else ""),
            },
        )
        _publish_result(jam_id, entry, snapshot_ts)
    return entry


def resolve_incident_for(
    jam_id: str,
    *,
    resolved_by: str = "Fairy Lines detector",
    persist_state: bool = True,
    patch_jam: bool = True,
    snapshot_ts: int | None = None,
) -> dict[str, Any]:
    entry = state.get(jam_id)
    if entry is None:
        return {}
    if entry.get("mode") == "replay" and resolved_by == "Fairy Lines detector":
        # tick resolve ignores replay; admin may still resolve with replay by-line
        pass
    iid = entry.get("incident_id")
    if not iid:
        return entry
    cfg = config.settings()
    http, body, text = client.resolve_incident(str(iid), resolved_by=resolved_by)
    at = state.utc_now_iso()
    responses = list(entry.get("responses") or [])
    responses.append({"at": at, "call": "resolve", "http": http, "body": body or {"raw": text}})

    already = False
    if http == 409 and text and "already resolved" in text.lower():
        already = True
    if http == 200 or already:
        resolved_at = payload.extract_attr_time(body, "resolved_at") or at
        status_s = payload.extract_status(body, "Resolved")
        entry = {
            **entry,
            "state": "resolved",
            "resolved_at": resolved_at,
            "responses": responses,
            "last_error": None,
            "reason": None,
        }
        if persist_state:
            state.put(jam_id, entry)
        if patch_jam:
            jam = jam_io.read_jam(jam_id) or {"jam_id": jam_id}
            bs = {
                "incident_id": entry.get("incident_id"),
                "url": payload.incident_url(
                    entry.get("incident_id"), mode=entry.get("mode") or "live", cfg=cfg
                ),
                "status": status_s,
                "created_at": entry.get("created_at") or at,
                "resolved_at": resolved_at,
                "http": http,
                "error": None,
            }
            messages = list(jam.get("messages") or [])
            messages.append(
                {
                    "ts": payload.format_local(payload.parse_ts(at)) or at,
                    "type": "resolve",
                    "title": resolved_by,
                    "body": resolved_by,
                    "sent": True,
                }
            )
            jam_io.update_jam(
                jam_id, {"messages": messages, "kind": "betterstack", "betterstack": bs}
            )
            if snapshot_ts is not None:
                _publish_result(jam_id, entry, snapshot_ts)
        return entry

    if http == 404:
        entry = {
            **entry,
            "state": "failed",
            "responses": responses,
            "last_error": text or "HTTP 404",
            "reason": None,
        }
        if persist_state:
            state.put(jam_id, entry)
        return entry

    # other 409: leave open for retry
    entry = {**entry, "responses": responses, "last_error": text}
    if persist_state:
        state.put(jam_id, entry)
    return entry


def _resolve_due(jams: dict, snapshot_ts: int, cfg: dict[str, Any]) -> None:
    window = config.PART_OF_WINDOW_S
    for jam_id, rec in jams.items():
        if not isinstance(rec, dict):
            continue
        if not rec.get("owner"):
            continue
        if rec.get("part_of"):
            continue
        cleared_ts = rec.get("cleared_ts")
        if cleared_ts is None:
            continue
        entry = state.get(jam_id)
        if entry is None:
            continue
        if entry.get("mode") == "replay":
            continue
        if entry.get("state") != "open":
            continue
        if int(snapshot_ts) < int(cleared_ts) + window:
            continue
        resolve_incident_for(
            jam_id,
            resolved_by="Fairy Lines detector",
            snapshot_ts=snapshot_ts,
        )


def _guard_reason(
    snapshot_ts: int, feed_ok: bool, cfg: dict[str, Any], *, mode: str
) -> str | None:
    if not feed_ok:
        return "feed_health"
    if state.is_paused():
        return "pause"
    if state.breaker_tripped():
        return "breaker"
    boot = state.boot_ts()
    if boot is not None and (time.time() - boot) < float(cfg["startup_grace_s"]):
        return "startup_grace"
    if (time.time() - int(snapshot_ts)) > float(cfg["stale_poll_s"]):
        return "stale_data"
    if mode == "live" and state.open_live_n() >= int(cfg["max_open"]):
        # pending about to be written also counts; open_live_n is current
        return "max_open"
    if not cfg.get("token") and not cfg.get("dry_run"):
        return "no_token"
    if not cfg.get("requester_email") and not cfg.get("dry_run"):
        return "no_requester_email"
    return None


def _blank_entry(mode: str, *, state_: str, reason: str | None = None) -> dict[str, Any]:
    return {
        "state": state_,
        "mode": mode,
        "incident_id": None,
        "created_at": None,
        "resolved_at": None,
        "responses": [],
        "last_error": None,
        "reason": reason if state_ == "suppressed" else None,
    }


def _jam_from_rec(jam_id: str, rec: dict[str, Any]) -> dict[str, Any]:
    jam_key = rec.get("jam_key") or jam_id.split("@", 1)[0]
    from_id, _, to_id = jam_key.partition(">")
    return {
        "jam_id": jam_id,
        "jam_key": jam_key,
        "from_name": rec.get("from_name") or from_id,
        "to_name": rec.get("to_name") or to_id,
        "t_start": rec.get("t_start"),
        "t_detect": rec.get("t_detect"),
        "severity": {"level": rec.get("level") or "major", "score": rec.get("score") or 0},
        "level": rec.get("level") or "major",
        "lines": list(rec.get("lines") or []),
        "observed": [
            {
                "ts": rec.get("t_detect") or "",
                "n_queued": int(rec.get("n_queued") or 2),
                "vehicles": [],
                "lines": list(rec.get("lines") or []),
            }
        ],
        "transitions": [
            {"ts": rec.get("t_detect") or "", "state": "INCIDENT", "signals": ["E1", "E2"]}
        ],
        "forecasts": list(rec.get("forecasts") or []),
        "messages": [],
        "part_of": rec.get("part_of"),
        "mode": "live",
        "kind": None,
        "betterstack": None,
    }


def _wait_forecast(
    jam_id: str, jam: dict[str, Any], cfg: dict[str, Any]
) -> dict[str, Any]:
    wait_s = float(cfg["forecast_wait_s"])
    if jam.get("forecasts"):
        return jam
    if wait_s <= 0:
        return jam
    deadline = time.time() + wait_s
    while time.time() < deadline:
        refreshed = jam_io.read_jam(jam_id)
        if refreshed and refreshed.get("forecasts"):
            return refreshed
        time.sleep(min(0.2, max(0.0, deadline - time.time())))
    return jam_io.read_jam(jam_id) or jam


def _write_jam_card(
    jam_id: str,
    jam: dict[str, Any],
    *,
    kind: str,
    sent: bool,
    create_body: dict[str, Any],
    betterstack: dict[str, Any],
) -> None:
    messages = list(jam.get("messages") or [])
    messages.append(
        {
            "ts": payload.format_local(payload.parse_ts(state.utc_now_iso()))
            or state.utc_now_iso(),
            "type": "create",
            "title": create_body.get("name") or "",
            "body": create_body.get("description") or "",
            "sent": sent,
        }
    )
    jam_io.update_jam(
        jam_id,
        {"messages": messages, "kind": kind, "betterstack": betterstack},
    )


def _publish_result(jam_id: str, entry: dict[str, Any], snapshot_ts: int) -> None:
    jam_io.publish_incident(
        {
            "jam_id": jam_id,
            "state": entry.get("state"),
            "incident_id": entry.get("incident_id"),
            "mode": entry.get("mode"),
            "snapshot_ts": snapshot_ts,
        },
        snapshot_ts,
    )


def _orphan_sweep() -> None:
    """Resolve open live incidents whose owner jam is gone (detector.yaml orphan_sweep)."""
    try:
        with open(config.detector_state_path(), encoding="utf-8") as f:
            det = json.load(f)
    except (OSError, json.JSONDecodeError):
        det = {}
    jams = det.get("jams") if isinstance(det, dict) else {}
    if not isinstance(jams, dict):
        jams = {}
    for jam_id, entry in list(state.get_all().items()):
        if entry.get("mode") == "replay":
            continue
        if entry.get("state") not in ("open", "pending"):
            continue
        in_state = jam_id in jams
        jam = jam_io.read_jam(jam_id)
        open_file = bool(jam and jam.get("t_clear") is None)
        if in_state or open_file:
            continue
        if entry.get("incident_id") and entry.get("state") == "open":
            resolve_incident_for(
                jam_id, resolved_by="Fairy Lines detector (orphan sweep)"
            )


def recover_pending() -> None:
    """On restart: pending entries look up then create (betterstack.md §7 step 8)."""
    cfg = config.settings()
    for jam_id, entry in list(state.get_all().items()):
        if entry.get("state") != "pending":
            continue
        http, found, _ = client.lookup_open_by_jam(jam_id)
        if found:
            iid = str(found[0].get("id") or "")
            entry = {
                **entry,
                "state": "open",
                "incident_id": iid or None,
                "created_at": entry.get("created_at") or state.utc_now_iso(),
                "last_error": None,
            }
            state.put(jam_id, entry)
            continue
        # leave pending; next tick / admin can recreate — write open after create
        jam = jam_io.read_jam(jam_id)
        if jam is None:
            continue
        _try_create(
            jam_id,
            {
                "jam_key": jam.get("jam_key"),
                "level": (jam.get("severity") or {}).get("level"),
                "owner": True,
                "part_of": jam.get("part_of"),
                "cleared_ts": None,
            },
            int(time.time()),
            True,
            cfg,
            mode=entry.get("mode") or "live",
            skip_autopost=True,
            jam_file=jam,
        )
