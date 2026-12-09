"""Live detector loop: poller calls on_poll once per poll."""

from __future__ import annotations

import json
import logging
import os
import tempfile
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Lock
from typing import Any

from monitor import bus
from monitor.detector import empty_state, step
from monitor.flags import bus_stalled_list, no_signal_list, prague_iso, tram_flags_list
from monitor.health import feed_health, get_detector_config
from monitor.jamfile import update_jam_file
from monitor.types import Row
from monitor.version import DETECTOR_VERSION

log = logging.getLogger(__name__)

_PRAGUE = timezone(timedelta(hours=1))
_lock = Lock()
_state: dict = empty_state()
_feed_ok: bool = False
_boot_ts: int | None = None
_last_snapshot_ts: int | None = None
_last_live_body: dict = {
    "ts": prague_iso(0),
    "feed_ok": False,
    "detector_version": int(DETECTOR_VERSION),
    "jams": [],
    "watch": [],
    "no_signal": [],
    "bus_stalled": [],
    "tram_flags": [],
}
_unhealthy_streak: int = 0
_last_healthy_snapshot_ts: int | None = None
_started: bool = False


def _data_dir() -> Path:
    return Path(os.environ.get("DATA_DIR", "/var/data"))


def _state_path() -> Path:
    return _data_dir() / "derived" / "detector_state.json"


def _atomic_write_json(path: Path, body: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".det-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(body, f, ensure_ascii=False, separators=(",", ":"))
            f.write("\n")
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _level_rank(level: str) -> int:
    return {"minor": 1, "major": 2, "critical": 3}.get(level, 0)


def _sort_jams(jams: list[dict]) -> list[dict]:
    return sorted(
        jams,
        key=lambda j: (
            -_level_rank(j.get("severity") or "minor"),
            -float(j.get("severity_score") or 0),
            j.get("t_start") or "",
        ),
    )


def _live_jam_item(jam: dict, area_name: str) -> dict:
    return {
        "jam_id": jam["jam_id"],
        "state": jam.get("state") or "INCIDENT",
        "edge": jam["jam_key"],
        "from_name": jam.get("from_name") or "",
        "to_name": jam.get("to_name") or "",
        "area_name": area_name,
        "lat": float(jam.get("lat") or 0),
        "lon": float(jam.get("lon") or 0),
        "t_start": prague_iso(int(jam["t_start"])),
        "t_detect": prague_iso(int(jam["t_detect"])),
        "t_clear": prague_iso(int(jam["t_clear"])) if jam.get("t_clear") is not None else None,
        "n_queued": int(jam.get("n_queued") or 0),
        "lines": list(jam.get("lines") or []),
        "severity": jam.get("level") or "minor",
        "severity_score": float(jam.get("score") or 0),
        "part_of": jam.get("part_of"),
        "members": list(jam.get("members") or []),
        "kind": jam.get("kind"),
        "mode": jam.get("mode") or "live",
        "incident_id": jam.get("incident_id"),
    }


def _build_live_body(state: dict, snapshot_ts: int, feed_ok_flag: bool) -> dict:
    jams_out: list[dict] = []
    by_id = state.get("jams") or {}
    for jam in by_id.values():
        state_name = jam.get("state")
        # Keep cleared owners 15 min (900 s retention already in state); live list: all non-dropped.
        if state_name == "CLEARED" and not jam.get("owner"):
            # Still show cleared non-owners briefly? Contract: cleared owner for 15 min.
            # Keep any CLEARED still in state (retention 900 s).
            pass
        area_name = jam.get("from_name") or ""
        if jam.get("owner") and jam.get("area") and jam["area"].get("name"):
            area_name = jam["area"]["name"]
        elif jam.get("part_of"):
            owner = by_id.get(jam["part_of"]) or {}
            if owner.get("area") and owner["area"].get("name"):
                area_name = owner["area"]["name"]
            else:
                area_name = owner.get("from_name") or area_name
        elif jam.get("area") and jam["area"].get("name"):
            area_name = jam["area"]["name"]
        item = _live_jam_item(jam, area_name)
        # LiveJam state enum has no WATCH.
        if item["state"] == "WATCH":
            continue
        jams_out.append(item)
    return {
        "ts": prague_iso(snapshot_ts),
        "feed_ok": bool(feed_ok_flag),
        "detector_version": int(DETECTOR_VERSION),
        "jams": _sort_jams(jams_out),
        "watch": [],  # CORE: always empty
        "no_signal": no_signal_list(state),
        "bus_stalled": bus_stalled_list(state),
        "tram_flags": tram_flags_list(state),
    }


def _writer_jams(state: dict) -> dict:
    out = {}
    for jam_id, jam in (state.get("jams") or {}).items():
        out[jam_id] = {
            "jam_key": jam.get("jam_key"),
            "level": jam.get("level"),
            "part_of": jam.get("part_of"),
            "owner": bool(jam.get("owner")),
            "t_clear": prague_iso(int(jam["t_clear"])) if jam.get("t_clear") is not None else None,
            "cleared_ts": jam.get("cleared_ts"),
        }
    return out


def _area_for_owner(state: dict, owner_id: str) -> dict | None:
    owner = (state.get("jams") or {}).get(owner_id)
    if not owner or not owner.get("owner"):
        return None
    jam_ids = [owner_id]
    members: set[str] = set(owner.get("members") or [])
    lines: set[str] = set(owner.get("lines") or [])
    attached_names: list[str] = []
    for jid, jam in (state.get("jams") or {}).items():
        if jam.get("part_of") == owner_id:
            jam_ids.append(jid)
            members.update(jam.get("members") or [])
            lines.update(jam.get("lines") or [])
            attached_names.extend([jam.get("from_name") or "", jam.get("to_name") or ""])
    from_name = owner.get("from_name") or ""
    to_name = owner.get("to_name") or ""
    name = from_name
    if attached_names:
        c_from = sum(1 for n in attached_names if n == from_name)
        c_to = sum(1 for n in attached_names if n == to_name)
        if c_to > c_from:
            name = to_name
    return {
        "name": name,
        "jam_ids": jam_ids,
        "trams_n": len(members),
        "lines": sorted(lines),
    }


def _write_jam_files(state: dict, events: list, snapshot_ts: int) -> None:
    """Write/update per-jam files for live transitions (keys except forecasts/messages/kind/betterstack)."""
    fired = {e["data"]["jam_id"] for e in events if e.get("type") == "jam"}
    for jam_id, jam in (state.get("jams") or {}).items():
        if jam_id not in fired and jam.get("state") == "CLEARED":
            # Still patch t_clear on clear event only (in fired).
            pass
        if jam_id not in fired and jam.get("_live_written"):
            # Update observed once per Prague minute when open.
            if jam.get("state") == "CLEARED":
                continue
        area = _area_for_owner(state, jam_id) if jam.get("owner") else None
        jam["area"] = area
        patch = {
            "jam_id": jam_id,
            "jam_key": jam["jam_key"],
            "mode": "live",
            "detector_version": int(DETECTOR_VERSION),
            "from_name": jam.get("from_name"),
            "to_name": jam.get("to_name"),
            "lat": jam.get("lat"),
            "lon": jam.get("lon"),
            "t_start": prague_iso(int(jam["t_start"])),
            "t_detect": prague_iso(int(jam["t_detect"])),
            "t_clear": prague_iso(int(jam["t_clear"])) if jam.get("t_clear") is not None else None,
            "severity": {"score": float(jam.get("score") or 0), "level": jam.get("level")},
            "part_of": jam.get("part_of"),
            "area": area,
            "transitions": list(jam.get("transitions") or []),
            "official": None,
        }
        if jam_id in fired or not jam.get("_live_written"):
            # First write: empty forecasts/messages placeholders only on create via update merge.
            if not jam.get("_live_written"):
                patch.setdefault("forecasts", [])
                patch.setdefault("messages", [])
                patch.setdefault("betterstack", None)
                patch.setdefault("kind", None)
                patch.setdefault("observed", [])
            try:
                update_jam_file(jam_id, patch)
                jam["_live_written"] = True
            except Exception:
                log.exception("jamfile write failed for %s", jam_id)

        # observed: one entry per Prague wall-clock minute
        if jam.get("state") != "CLEARED":
            minute = datetime.fromtimestamp(snapshot_ts, tz=_PRAGUE).strftime("%Y%m%d%H%M")
            if jam.get("_obs_minute") != minute:
                jam["_obs_minute"] = minute
                obs = {
                    "ts": prague_iso(snapshot_ts),
                    "n_queued": int(jam.get("n_queued") or 0),
                    "vehicles": list(jam.get("members") or []),
                    "lines": list(jam.get("lines") or []),
                }
                try:
                    path = _data_dir() / "derived" / "jams" / f"{jam_id}.json"
                    if path.exists():
                        with path.open(encoding="utf-8") as f:
                            body = json.load(f)
                        observed = list(body.get("observed") or [])
                        observed.append(obs)
                        update_jam_file(jam_id, {"observed": observed, **{k: patch[k] for k in ("n_queued",) if False}})
                        update_jam_file(
                            jam_id,
                            {
                                "severity": patch["severity"],
                                "part_of": patch["part_of"],
                                "area": area,
                                "transitions": patch["transitions"],
                                "t_clear": patch["t_clear"],
                                "observed": observed,
                            },
                        )
                except Exception:
                    log.exception("observed update failed for %s", jam_id)


def _submit_forecast(jam_id: str, jam_key: str, t_detect: int, delays: dict[str, int]) -> None:
    try:
        import sim
        from sim.pool import POOL  # type: ignore
    except Exception:
        return

    def _done(fut: Any) -> None:
        try:
            frames = fut.result()
        except Exception:
            log.exception("jam_forecast failed for %s", jam_id)
            return
        delay_source = "live" if delays else "timetable"
        update_jam_file(
            jam_id,
            {
                "forecasts": [
                    {
                        "asof": prague_iso(t_detect),
                        "delay_source": delay_source,
                        "frames": frames,
                    }
                ]
            },
        )

    try:
        graph = sim.today_graph()
        trips = sim.today_stop_times()
        fut = POOL.submit_background(sim.jam_forecast, jam_key, t_detect, graph, trips, delays)
        if fut is not None:
            fut.add_done_callback(_done)
    except Exception:
        log.exception("forecast submit failed for %s", jam_id)


def start() -> None:
    """Load detector_state.json, record boot time, start Better Stack writer. < 1 s."""
    global _state, _boot_ts, _started, _last_snapshot_ts
    with _lock:
        _boot_ts = int(datetime.now(tz=timezone.utc).timestamp())
        path = _state_path()
        if path.exists():
            try:
                with path.open(encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    _state = loaded
                    _last_snapshot_ts = int(loaded.get("snapshot_ts") or 0) or None
            except Exception:
                log.exception("detector_state.json unreadable; starting empty")
                _state = empty_state()
        else:
            log.info("detector_state.json missing; starting empty")
            _state = empty_state()
        _started = True
    try:
        from monitor.incidents import writer as incidents_writer

        incidents_writer.start()
    except Exception:
        log.info("monitor.incidents.writer.start unavailable; continuing")


def feed_ok() -> bool:
    return bool(_feed_ok)


def current_live_body() -> dict:
    with _lock:
        return deepcopy(_last_live_body)


def on_poll(
    rows: list[Row],
    snapshot_ts: int,
    http_ok: bool,
    feed_header_ts: int,
    delays: dict[str, int],
) -> None:
    """One poll tick. Never blocks > 1 s on step; writer is fire-and-forget."""
    global _state, _feed_ok, _last_live_body, _unhealthy_streak, _last_healthy_snapshot_ts, _last_snapshot_ts

    tram_prefix = get_detector_config()["vehicle_id_prefixes"]["tram"]["prefix"]
    tram_rows = [r for r in rows if str(r.get("vehicle_id") or "").startswith(tram_prefix)]

    health = feed_health(http_ok, snapshot_ts, feed_header_ts, snapshot_ts, tram_rows)
    ok = bool(health["feed_ok"])

    cfg = get_detector_config()["feed_health"]
    max_feed_age_s = int(cfg["max_feed_age_s"]["value"])
    gap_before = False
    if not ok:
        _unhealthy_streak += 1
    else:
        if _unhealthy_streak >= 2:
            gap_before = True
        if (
            _last_healthy_snapshot_ts is not None
            and snapshot_ts - int(_last_healthy_snapshot_ts) > max_feed_age_s
        ):
            gap_before = True
        _unhealthy_streak = 0
        _last_healthy_snapshot_ts = snapshot_ts

    # Boot gap: time between saved snapshot_ts and first new snapshot.
    if _last_snapshot_ts is not None and _state.get("snapshot_ts") and snapshot_ts > int(_state["snapshot_ts"]):
        if _started and _boot_ts and abs(snapshot_ts - int(_state["snapshot_ts"])) > max_feed_age_s:
            # First polls after boot with a hole → gap_before once.
            if _last_snapshot_ts == _state.get("snapshot_ts"):
                gap_before = True

    matcher = None
    stop_times = None
    try:
        import sim

        matcher = sim.EdgeMatcher(sim.today_graph(), sim.today_stop_times())
        stop_times = sim.today_stop_times()
    except Exception:
        matcher = _NullMatcher()
        stop_times = _NullStopTimes()

    from monitor.types import StepContext

    ctx = StepContext(
        snapshot_ts=int(snapshot_ts),
        feed_ok=ok,
        gap_before=gap_before,
        matcher=matcher,
        stop_times=stop_times,
        delays=dict(delays or {}),
    )

    with _lock:
        new_state, events = step(_state, tram_rows, ctx)
        _state = new_state
        _feed_ok = ok
        _last_snapshot_ts = snapshot_ts
        _last_live_body = _build_live_body(_state, snapshot_ts, ok)
        try:
            _atomic_write_json(_state_path(), {k: v for k, v in _state.items() if not str(k).startswith("_")})
        except Exception:
            log.exception("failed to persist detector_state.json")

    published = []
    for ev in events:
        if ev.get("type") == "jam":
            published.append(bus.publish("jam", ev["data"], snapshot_ts))
            data = ev["data"]
            if data.get("type") == "incident" and not data.get("reopened"):
                jam = (_state.get("jams") or {}).get(data["jam_id"])
                if jam:
                    _write_jam_files(_state, [ev], snapshot_ts)
                    _submit_forecast(data["jam_id"], data["jam_key"], int(jam["t_detect"]), delays)
            else:
                _write_jam_files(_state, [ev], snapshot_ts)
        else:
            published.append(ev)

    try:
        from monitor.incidents import writer as incidents_writer

        incidents_writer.on_tick(events, _writer_jams(_state), snapshot_ts, ok)
    except Exception:
        pass


class _NullMatcher:
    graph: dict = {"edges": {}}

    def match(self, row: Row):  # noqa: ANN001
        return None


class _NullStopTimes:
    def trip_stops(self, trip_id: str):  # noqa: ANN001
        return []

    def first_departure_s(self, trip_id: str):  # noqa: ANN001
        return None

    def in_gtfs(self, trip_id: str) -> bool:
        return False
