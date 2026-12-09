"""Lazy re-exports for every sim name in contracts/module-interfaces.md."""

from __future__ import annotations

from importlib import import_module
from typing import Any

# name -> submodule that will define it (L2 / L3). Attribute load is deferred
# so `import sim` works before those modules merge.
# StopTimes also exposes trip_ids (list of trip ids for the service date):
# coordinator ruling in notes.md Decisions — not in frozen module-interfaces.md;
# L3 duck-types it. Loaded with StopTimes from sim.timetable.
_EXPORTS: dict[str, str] = {
    "StopTimes": "sim.timetable",
    "load_stop_times": "sim.timetable",
    "today_stop_times": "sim.timetable",
    "build_segment_graph": "sim.graph",
    "write_segment_graph": "sim.graph",
    "today_graph": "sim.graph",
    "EdgeMatcher": "sim.matching",
    "snowdrift": "sim.engine",
    "closure": "sim.engine",
    "closure_gz": "sim.engine",
    "jam_forecast": "sim.engine",
    "resolve_presets": "sim.engine",
    "ENGINE_VERSION": "sim.engine",
    "POOL": "sim.pool",
    "ComputePool": "sim.pool",
}

__all__ = list(_EXPORTS)


def __getattr__(name: str) -> Any:
    mod_name = _EXPORTS.get(name)
    if mod_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(mod_name), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(_EXPORTS))
