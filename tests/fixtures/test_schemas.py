"""Fixture bodies validate against contracts/schemas (7.1 acceptance)."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT / "fixtures"
SCHEMAS = ROOT / "contracts" / "schemas"


def _load(path: Path) -> object:
    if path.suffix == ".gz":
        with gzip.open(path, "rb") as f:
            return json.loads(f.read().decode("utf-8"))
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def registry() -> Registry:
    resources = []
    for path in SCHEMAS.glob("*.json"):
        schema = json.loads(path.read_text(encoding="utf-8"))
        resources.append((path.name, Resource.from_contents(schema)))
    reg: Registry = Registry()
    for uri, resource in resources:
        reg = reg.with_resource(uri, resource)
        # also by $id basename if present
        contents = resource.contents
        if isinstance(contents, dict) and "$id" in contents:
            reg = reg.with_resource(contents["$id"], resource)
    return reg


def _validator(schema_name: str, registry: Registry, def_name: str | None = None):
    schema = json.loads((SCHEMAS / schema_name).read_text(encoding="utf-8"))
    if def_name:
        schema = {"$ref": f"{schema_name}#/$defs/{def_name}"}
    return Draft202012Validator(schema, registry=registry)


def test_jam_file(registry: Registry) -> None:
    meta = _load(FIX / "meta.json")
    assert isinstance(meta, dict)
    jam_id = meta["sample_jam_id"]
    body = _load(FIX / "jams" / f"{jam_id}.json")
    _validator("incident.json", registry).validate(body)


def test_live_incidents(registry: Registry) -> None:
    body = _load(FIX / "api" / "incidents_live.json")
    _validator("incident.json", registry, "LiveIncidents").validate(body)


def test_anomalies_day(registry: Registry) -> None:
    body = _load(FIX / "api" / "anomalies_day.json")
    _validator("incident.json", registry, "AnomalyDay").validate(body)
    assert body["gaps"], "fixture day must include gaps[]"


def test_history_index(registry: Registry) -> None:
    body = _load(FIX / "history" / "index.json.gz")
    _validator("history.json", registry).validate(body)


def test_topology(registry: Registry) -> None:
    body = _load(FIX / "api" / "topology.json")
    _validator("derived.json", registry, "SegmentGraph").validate(body)


def test_presets(registry: Registry) -> None:
    body = _load(FIX / "api" / "presets.json")
    assert isinstance(body, dict)
    assert body.get("service_date") and isinstance(body.get("presets"), list) and body["presets"]
    v = _validator("derived.json", registry, "Preset")
    for item in body["presets"]:
        v.validate(item)


def test_detector_vectors_load() -> None:
    """7.1 acceptance: detector.yaml test vectors load."""
    data = yaml.safe_load((ROOT / "contracts" / "detector.yaml").read_text())
    block = data["test_vectors"]
    vectors = block["vectors"]
    assert isinstance(vectors, list) and vectors
    assert any(v.get("id") == "V01" for v in vectors if isinstance(v, dict))


def test_sample_alerts_exist_for_fixture_day() -> None:
    """Fixture day holds alerts rows in samples/ (7.1 acceptance)."""
    import duckdb

    con = duckdb.connect()
    n = con.execute(
        "SELECT count(*) FROM 'samples/lake/alerts/dt=2026-12-02/h=*.parquet'"
    ).fetchone()[0]
    assert n > 0


def test_closure_has_61_frames() -> None:
    body = _load(FIX / "api" / "closure.json")
    assert isinstance(body, dict)
    assert len(body["frames"]) == 61
    assert body["null_check"]["added_delay_min"] == 0


def test_chunks_exist() -> None:
    chunks = list((FIX / "chunks").rglob("*.json.gz"))
    assert len(chunks) >= 2
    for path in chunks:
        body = _load(path)
        assert body["v"] == 1
        assert body["step_s"] == 10
        assert len(body["d"]) == 29
