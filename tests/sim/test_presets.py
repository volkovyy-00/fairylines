"""resolve_presets from contracts/presets.json."""

from __future__ import annotations

from sim.engine import resolve_presets


def test_named_presets_resolve(busy_graph) -> None:
    presets = resolve_presets(busy_graph)
    by_id = {p["id"]: p for p in presets}
    assert "trunk-karlovo-moran" in by_id
    assert "single-cechuv-malostranska" in by_id
    trunk = by_id["trunk-karlovo-moran"]
    assert trunk["target_kind"] == "edge"
    assert trunk["target"] == "U237Z1P>U237Z4P"
    assert trunk["minutes"] == 30
    assert trunk["trams_per_h"] == 34
    assert trunk["lines_n"] == 5
    assert trunk["label"] == "Karlovo nám. to Moráň"
    single = by_id["single-cechuv-malostranska"]
    assert single["target"] == "U68Z1P>U360Z1P"
    assert single["trams_per_h"] == 7
    assert single["lines_n"] == 1


def test_generate_ten_busy_edges(busy_graph) -> None:
    presets = resolve_presets(busy_graph)
    busy = [p for p in presets if p["id"].startswith("busy-")]
    assert len(busy) == 10
    assert [p["id"] for p in busy] == [f"busy-{i}" for i in range(1, 11)]
    # Named presets come first, in contracts/presets.json order.
    assert presets[0]["id"] == "trunk-karlovo-moran"
    assert presets[1]["id"] == "single-cechuv-malostranska"
    named_targets = {presets[0]["target"], presets[1]["target"]}
    for p in busy:
        assert p["target"] not in named_targets
        assert p["minutes"] == 30
        assert p["target_kind"] == "edge"
        assert " to " in p["label"]


def test_dropped_when_names_missing(busy_graph) -> None:
    # Remove Karlovo→Moráň edges; named trunk preset must be dropped.
    g = {
        **busy_graph,
        "edges": [
            e
            for e in busy_graph["edges"]
            if not (e["from_name"] == "Karlovo náměstí" and e["to_name"] == "Moráň")
        ],
    }
    presets = resolve_presets(g)
    ids = {p["id"] for p in presets}
    assert "trunk-karlovo-moran" not in ids
    assert "single-cechuv-malostranska" in ids
