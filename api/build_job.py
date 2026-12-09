"""POST /admin/build background chain (chunks → batch; S7 skipped in CORE)."""

from __future__ import annotations

import logging
import multiprocessing as mp
import os
from datetime import datetime, timedelta
from typing import Any

from api import config
from api.chunks import build_all_missing_closed_chunks
from api.store import (
    STORE,
    ensure_data_dirs,
    load_history_index_gz,
    load_manifest_from_disk,
)
from api.timeutil import PRAGUE, prague_today

log = logging.getLogger("api.build")

_proc: mp.Process | None = None
_was_alive: bool = False


def build_is_running() -> bool:
    global _proc, _was_alive
    if _proc is not None and _proc.is_alive():
        _was_alive = True
        return True
    if _proc is not None and not _proc.is_alive():
        _proc = None
        STORE.set_build_alive(False)
        if _was_alive:
            _was_alive = False
            try:
                reload_derived_into_store()
            except Exception:
                log.exception("reload after build exit failed")
    return False


def start_build() -> tuple[int, dict[str, str] | None]:
    """
    Start background build. Returns (status_code, error_body_or_None).
    202 -> accepted; 409 -> already running.
    """
    global _proc, _was_alive
    if build_is_running():
        return 409, {
            "error": "build_running",
            "detail": "A build is already running; nothing was started.",
        }

    ensure_data_dirs()
    marker = config.build_marker_path()
    marker.write_text(str(os.getpid()), encoding="utf-8")

    ctx = mp.get_context("spawn")
    _proc = ctx.Process(target=_build_worker, name="fairylines-build", daemon=True)
    STORE.set_build_alive(True)
    _was_alive = True
    _proc.start()
    return 202, None


def _build_worker() -> None:
    """Runs in a child process. Removes build.running only on full success."""
    logging.basicConfig(level=logging.INFO)
    log.info("build started")
    try:
        # (1) chunks
        counts = build_all_missing_closed_chunks()
        log.info("chunks written: %s", counts)

        # reload manifest into a side channel file for parent? Parent reloads on next stats.
        # (2) batch detector — try/except while L5 absent
        days = _batch_days()
        try:
            from monitor import batch as monitor_batch  # type: ignore[attr-defined]

            result = monitor_batch.run_batch(days)
            log.info("batch result: %s", result)
        except Exception:
            log.exception("monitor.batch absent or failed; chunks-only build")

        # refresh history index bytes are on disk for parent to pick up
        log.info("build succeeded")
        try:
            config.build_marker_path().unlink(missing_ok=True)
        except TypeError:
            # py<3.8 style — not needed on 3.12
            p = config.build_marker_path()
            if p.exists():
                p.unlink()
    except Exception:
        log.exception("build failed; leaving build.running marker")
        # marker stays -> interrupted after parent notices process death


def _batch_days() -> list[str]:
    """Prague days from manifest first_ts through yesterday (never today)."""
    today = prague_today()
    manifest = None
    try:
        from ingest import lake  # type: ignore[attr-defined]

        manifest = lake.read_manifest()
    except Exception:
        manifest = load_manifest_from_disk()
    if not manifest or not manifest.get("first_ts"):
        return []
    first = datetime.fromisoformat(manifest["first_ts"].replace("Z", "+00:00"))
    d = first.astimezone(PRAGUE).date()
    out: list[str] = []
    while d < today:
        out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def after_upload(path: str) -> None:
    """Build that hour's chunks after a successful PUT; reload manifest."""
    # path like lake/positions/dt=YYYY-MM-DD/h=HH.parquet
    try:
        if path == "lake/manifest.json":
            manifest = load_manifest_from_disk()
            STORE.set_manifest(manifest)
            return
        if "/dt=" in path and path.endswith(".parquet") and "positions" in path:
            # extract day
            part = path.split("dt=", 1)[1]
            day_s = part.split("/", 1)[0]
            from datetime import date as date_cls

            day = date_cls.fromisoformat(day_s)
            from api.chunks import build_missing_chunks_for_day, build_today_closed_chunks
            from api.timeutil import is_today_prague

            if is_today_prague(day_s):
                build_today_closed_chunks(rebuild=True)
            else:
                build_missing_chunks_for_day(day)
    except Exception:
        log.exception("post-upload chunk build failed for %s", path)


def sync_parent_build_flag() -> None:
    """Called from healthz/stats: clear alive flag if child exited."""
    build_is_running()
    if not build_is_running() and STORE.build_state() == "running":
        STORE.set_build_alive(False)


def reload_derived_into_store() -> None:
    STORE.set_manifest(load_manifest_from_disk())
    STORE.set_history_index_gz(load_history_index_gz())
    try:
        from api.stats_assemble import refresh_stats

        refresh_stats()
    except Exception:
        log.exception("stats refresh failed")
