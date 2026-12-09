"""Render resilience: import without PyYAML; skip days missing GTFS."""

from __future__ import annotations

import builtins
import importlib
import sys
from datetime import date
from pathlib import Path

import pytest


def test_batch_imports_without_pyyaml(monkeypatch: pytest.MonkeyPatch):
    """Render installs requirements.txt only; PyYAML is requirements-dev today."""
    real_import = builtins.__import__

    def blocked(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "yaml" or name.startswith("yaml."):
            raise ModuleNotFoundError("No module named 'yaml'")
        return real_import(name, globals, locals, fromlist, level)

    # Drop cached modules so import re-runs
    for key in list(sys.modules):
        if key == "monitor.batch" or key.startswith("monitor.batch."):
            del sys.modules[key]

    monkeypatch.setattr(builtins, "__import__", blocked)
    import monitor.batch as batch

    importlib.reload(batch)
    cfg = batch._load_lead_cfg()
    assert cfg["window_before_s"] == 900
    assert cfg["window_after_s"] == 3600
    assert cfg["poll_interval_s"] == 60


def test_run_batch_skips_days_without_gtfs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Manifest first_ts can precede any GTFS zip; those days must not abort the pass."""
    samples = Path(__file__).resolve().parents[2] / "samples"
    data = tmp_path / "data"
    data.mkdir()
    (data / "lake").symlink_to(samples / "lake", target_is_directory=True)
    (data / "gtfs").symlink_to(samples / "gtfs", target_is_directory=True)
    (data / "derived").mkdir()
    monkeypatch.setenv("DATA_DIR", str(data))
    monkeypatch.setattr("monitor.batch._today_prague", lambda: date(2026, 12, 9))

    # Force fresh lead cfg
    import monitor.batch as batch

    batch._LEAD_CFG = None

    # Include Nov 30 (no GTFS under samples) and Dec 2 (has GTFS + positions)
    result = batch.run_batch(["2026-11-30", "2026-12-02"])
    assert result["days"] == 1  # only Dec 2 processed
    assert (data / "derived" / "history" / "index.json.gz").is_file()
    assert (data / "derived" / "stats.json").is_file()
    # Nov 30 not marked done (retry when GTFS appears)
    assert not (data / "derived" / "jams" / "_done" / "2026-11-30").is_file()
    assert (data / "derived" / "jams" / "_done" / "2026-12-02").is_file()
