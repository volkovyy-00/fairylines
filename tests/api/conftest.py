"""API test fixtures: temp DATA_DIR, tokens, no Golemio poller."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def api_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv("DATA_DIR", str(data))
    # Fixture-only values for local pytest; not deploy secrets.
    monkeypatch.setenv("ADMIN_TOKEN", "pytest-admin-fixture")  # pragma: allowlist secret
    monkeypatch.setenv("RENDER_UPLOAD_TOKEN", "pytest-upload-fixture")  # pragma: allowlist secret
    monkeypatch.setenv("FAIRYLINES_DISABLE_POLLER", "1")
    monkeypatch.delenv("GOLEMIO_KEY", raising=False)
    # Reset process-level store between tests
    from api.store import STORE, ensure_data_dirs

    ensure_data_dirs()
    STORE.set_topology(None)
    STORE.set_presets(None)
    STORE.set_manifest(None)
    STORE.set_history_index_gz(None)
    STORE.set_featured(None)
    STORE.set_feed_ok(False)
    STORE.set_build_alive(False)
    STORE.empty_incidents_refresh()
    from api.store import _empty_live

    STORE.set_live(_empty_live())
    yield data


@pytest.fixture()
def client(api_env: Path):
    # Import after env is set so config.data_dir() sees it
    from api.main import app

    with TestClient(app) as c:
        yield c
