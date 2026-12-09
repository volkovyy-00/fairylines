"""Admin helpers for Better Stack (contracts/module-interfaces.md)."""

from __future__ import annotations

import time
from typing import Any

from monitor.incidents import client, config, jam_io, payload, state, writer


def pause() -> dict:
    """POST /admin/betterstack/pause."""
    state.set_paused(True)
    return {"paused": True, "breaker_tripped": state.breaker_tripped()}


def resume() -> dict:
    """POST /admin/betterstack/resume; also resets the breaker."""
    state.set_paused(False)
    state.clear_breaker()
    return {"paused": False, "breaker_tripped": False}


def stats_block() -> dict:
    """openapi Stats.betterstack."""
    cfg = config.settings()
    return {
        "autopost": bool(cfg["autopost"]),
        "dry_run": bool(cfg["dry_run"]),
        "paused": state.is_paused(),
        "open_n": state.open_live_n(),
        "breaker_tripped": state.breaker_tripped(),
    }


def replay_post(jam_id: str) -> tuple[int, dict]:
    """
    POST /admin/incident/{jam_id} body semantics.

    Kickoff §3.7: while BETTERSTACK_REHEARSAL=true, write only responses[] evidence in the
    returned entry — do not persist the state entry, do not touch featured.json or the jam
    file. Return the state entry in the 200 body.
    """
    cfg = config.settings()
    rehearsal = bool(cfg["rehearsal"])

    jam = jam_io.read_jam(jam_id)
    if jam is None:
        return 404, {
            "error": "not_found",
            "detail": f"Jam {jam_id} not found.",
        }

    existing = state.get(jam_id)

    # Idempotency (betterstack.md §7 step 3, §9)
    if existing is not None:
        st = existing.get("state")
        mode = existing.get("mode")
        iid = existing.get("incident_id")
        if st in ("pending", "resolved") or (st == "open" and mode == "live"):
            label = st if st != "open" else f"open/{mode}"
            return 409, {
                "error": "already_posted",
                "detail": (
                    f"Jam {jam_id} already has incident {iid} ({label})."
                ),
            }
        if st == "open" and mode == "replay" and iid:
            # resolve-only retry; not a create; not counted by breaker
            entry = writer.resolve_incident_for(
                jam_id,
                resolved_by="Fairy Lines detector (replay)",
                persist_state=not rehearsal,
                patch_jam=not rehearsal,
                snapshot_ts=int(time.time()),
            )
            if rehearsal:
                # do not save; return entry
                return 200, entry
            return 200, state.get(jam_id) or entry
        # suppressed / failed / dry_run: replace
        if not rehearsal:
            state.delete(jam_id)

    # Guards shared with live create (ignore AUTOPOST)
    boot = state.boot_ts()
    if boot is None:
        state.set_boot_ts(time.time() - float(cfg["startup_grace_s"]) - 1)
        boot = state.boot_ts()
    now = time.time()
    if boot is not None and (now - boot) < float(cfg["startup_grace_s"]):
        entry = writer._blank_entry(  # noqa: SLF001
            "replay", state_="suppressed", reason="startup_grace"
        )
        if not rehearsal:
            state.put(jam_id, entry)
        return 200, entry

    # Feed must be healthy for replay post
    try:
        from monitor.live import feed_ok as live_feed_ok  # type: ignore

        ok = bool(live_feed_ok())
    except ImportError:
        ok = True
    if not ok:
        entry = writer._blank_entry(  # noqa: SLF001
            "replay", state_="suppressed", reason="feed_health"
        )
        if not rehearsal:
            state.put(jam_id, entry)
        return 200, entry

    if not rehearsal:
        jam = jam_io.ensure_forecast_for_featured(jam_id, jam)

    rec = {
        "jam_key": jam.get("jam_key") or jam_id.split("@", 1)[0],
        "level": (jam.get("severity") or {}).get("level") or "major",
        "owner": True,
        "part_of": None,
        "cleared_ts": None,
        "from_name": jam.get("from_name"),
        "to_name": jam.get("to_name"),
        "lines": _lines_of(jam),
        "n_queued": _n_queued(jam),
        "t_start": jam.get("t_start"),
        "t_detect": jam.get("t_detect"),
        "forecasts": jam.get("forecasts") or [],
    }

    entry = writer._try_create(  # noqa: SLF001
        jam_id,
        rec,
        int(now),
        True,
        cfg,
        mode="replay",
        skip_autopost=True,
        jam_file=jam,
        persist_state=not rehearsal,
        patch_jam=not rehearsal,
    )

    if not entry:
        return 500, {
            "error": "busy",
            "detail": "Better Stack create produced no state entry.",
        }

    # Dry run stops here (no resolve call)
    if entry.get("state") == "dry_run":
        if not rehearsal:
            jam_io.write_featured(jam_id)
        return 200, entry

    if entry.get("state") == "suppressed":
        return 200, entry

    if entry.get("state") == "failed":
        return 200, entry

    # Resolve at once (section 9)
    if entry.get("incident_id"):
        if rehearsal:
            # Resolve for real so the owner can delete the [TEST] incident, but keep
            # responses only on the returned entry (kickoff §3.7: no state/featured/jam write).
            http, body, text = client.resolve_incident(
                str(entry["incident_id"]),
                resolved_by="Fairy Lines detector (replay)",
            )
            at = state.utc_now_iso()
            responses = list(entry.get("responses") or [])
            responses.append(
                {
                    "at": at,
                    "call": "resolve",
                    "http": http,
                    "body": body or {"raw": text},
                }
            )
            already = http == 409 and text and "already resolved" in text.lower()
            if http == 200 or already:
                entry = {
                    **entry,
                    "state": "resolved",
                    "resolved_at": payload.extract_attr_time(body, "resolved_at") or at,
                    "responses": responses,
                    "last_error": None,
                    "reason": None,
                }
            else:
                entry = {
                    **entry,
                    "responses": responses,
                    "last_error": text or f"HTTP {http}",
                }
            # Explicitly do not save state / featured / jam file.
            return 200, entry

        entry = writer.resolve_incident_for(
            jam_id,
            resolved_by="Fairy Lines detector (replay)",
            persist_state=True,
            patch_jam=True,
            snapshot_ts=int(now),
        )
        jam_io.write_featured(jam_id)
        jam_io.publish_incident(
            {
                "jam_id": jam_id,
                "state": entry.get("state"),
                "incident_id": entry.get("incident_id"),
                "mode": "replay",
                "snapshot_ts": int(now),
            },
            int(now),
        )
        return 200, state.get(jam_id) or entry

    return 200, entry


def _lines_of(jam: dict[str, Any]) -> list[str]:
    observed = jam.get("observed") or []
    if observed and isinstance(observed[-1], dict):
        return list(observed[-1].get("lines") or [])
    return []


def _n_queued(jam: dict[str, Any]) -> int:
    observed = jam.get("observed") or []
    if observed and isinstance(observed[-1], dict):
        return int(observed[-1].get("n_queued") or 0)
    return 0
