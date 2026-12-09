"""Synthetic segment graph and StopTimes for L3 Snowdrift / closure tests."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

PRAGUE = ZoneInfo("Europe/Prague")

# Fixed Prague mark used as t0 across engine tests.
T0_MARK = "20261209T1700"
T0_DT = datetime.strptime(T0_MARK, "%Y%m%dT%H%M").replace(tzinfo=PRAGUE)
T0_EPOCH = int(T0_DT.timestamp())


def _rates(h17: float, peak: float | None = None) -> list[float]:
    rates = [0.0] * 24
    rates[17] = float(h17)
    if peak is not None:
        rates[8] = float(peak)
    else:
        rates[8] = float(h17)
    return rates


def make_edge(
    eid: str,
    *,
    from_name: str,
    to_name: str,
    length_m: float = 350.0,
    storage: int | None = None,
    lines: list[str] | None = None,
    h17: float = 30.0,
    peak: float | None = None,
    next_ids: list[str] | None = None,
) -> dict:
    a, b = eid.split(">", 1)
    stor = storage if storage is not None else max(1, int(length_m // 35))
    return {
        "id": eid,
        "from": a,
        "to": b,
        "from_name": from_name,
        "to_name": to_name,
        "length_m": length_m,
        "storage": stor,
        "lines": lines or ["22"],
        "trams_per_h": _rates(h17, peak),
        "next": next_ids or [],
        "geom": [[50.0, 14.0], [50.001, 14.001]],
    }


def make_stop(sid: str, name: str, area_key: str, lat: float = 50.0, lon: float = 14.0) -> dict:
    return {"id": sid, "name": name, "area_key": area_key, "lat": lat, "lon": lon}


@dataclass
class FakeStopTimes:
    """Minimal StopTimes with approved ``trip_ids`` list attribute."""

    _trips: dict[str, list[tuple[int, str, int, int]]] = field(default_factory=dict)
    trip_ids: list[str] = field(default_factory=list)

    def trip_stops(self, trip_id: str) -> list[tuple[int, str, int, int]]:
        return list(self._trips.get(trip_id, []))

    def first_departure_s(self, trip_id: str) -> int | None:
        stops = self._trips.get(trip_id)
        if not stops:
            return None
        return min(s[3] for s in stops)

    def in_gtfs(self, trip_id: str) -> bool:
        return trip_id in self._trips

    def add_trip(
        self,
        trip_id: str,
        stops: list[tuple[int, str, int, int]],
    ) -> None:
        self._trips[trip_id] = stops
        self.trip_ids = sorted(self._trips.keys())


@pytest.fixture
def busy_graph() -> dict:
    """Two-direction trunk + a quiet opposite; Karlovo/Moráň names for presets."""
    # Karlovo náměstí platforms U237Z1P, U237Z2P share area:U237Z1P
    # Moráň platform U237Z4P area:U237Z4P
    # Čechův most / Malostranská for the single-line preset
    e_km = make_edge(
        "U237Z1P>U237Z4P",
        from_name="Karlovo náměstí",
        to_name="Moráň",
        length_m=200.0,
        storage=2,
        lines=["3", "4", "10", "16", "22"],
        h17=34.0,
        peak=60.0,
        next_ids=["U237Z4P>U999Z1P"],
    )
    e_mk = make_edge(
        "U237Z4P>U237Z1P",
        from_name="Moráň",
        to_name="Karlovo náměstí",
        length_m=200.0,
        storage=2,
        lines=["3", "4", "10", "16", "22"],
        h17=34.0,
        peak=60.0,
    )
    e_cm = make_edge(
        "U68Z1P>U360Z1P",
        from_name="Čechův most",
        to_name="Malostranská",
        length_m=400.0,
        storage=5,
        lines=["17"],
        h17=7.0,
        peak=7.0,
    )
    e_mc = make_edge(
        "U360Z1P>U68Z1P",
        from_name="Malostranská",
        to_name="Čechův most",
        length_m=400.0,
        storage=5,
        lines=["17"],
        h17=7.0,
        peak=7.0,
    )
    # Extra leaving edge from another Karlovo platform (stop-area expansion).
    e_k2 = make_edge(
        "U237Z2P>U500Z1P",
        from_name="Karlovo náměstí",
        to_name="Outbound",
        length_m=140.0,
        storage=2,
        lines=["22"],
        h17=12.0,
    )
    # Quiet empty edge (no trips).
    e_empty = make_edge(
        "U800Z1P>U800Z2P",
        from_name="Empty A",
        to_name="Empty B",
        length_m=100.0,
        storage=1,
        lines=["99"],
        h17=0.0,
        peak=0.0,
    )
    # Filler busy edges for generate N=10.
    fillers = []
    for i in range(12):
        fillers.append(
            make_edge(
                f"UF{i:02d}Z1P>UF{i:02d}Z2P",
                from_name=f"Busy{i}A",
                to_name=f"Busy{i}B",
                length_m=175.0,
                h17=20.0 - i * 0.5,
                lines=["1"],
            )
        )
    stops = [
        make_stop("U237Z1P", "Karlovo náměstí", "area:U237Z1P"),
        make_stop("U237Z2P", "Karlovo náměstí", "area:U237Z1P"),
        make_stop("U237Z4P", "Moráň", "area:U237Z4P"),
        make_stop("U68Z1P", "Čechův most", "area:U68Z1P"),
        make_stop("U360Z1P", "Malostranská", "area:U360Z1P"),
        make_stop("U500Z1P", "Outbound", "area:U500Z1P"),
        make_stop("U800Z1P", "Empty A", "area:U800Z1P"),
        make_stop("U800Z2P", "Empty B", "area:U800Z2P"),
        make_stop("U999Z1P", "Downstream", "area:U999Z1P"),
    ]
    for i in range(12):
        stops.append(make_stop(f"UF{i:02d}Z1P", f"Busy{i}A", f"area:UF{i:02d}Z1P"))
        stops.append(make_stop(f"UF{i:02d}Z2P", f"Busy{i}B", f"area:UF{i:02d}Z2P"))
    return {
        "service_date": "2026-12-09",
        "spacing_m": 35,
        "edges": [e_km, e_mk, e_cm, e_mc, e_k2, e_empty, *fillers],
        "stops": stops,
    }


@pytest.fixture
def busy_trips() -> FakeStopTimes:
    """Many trams through Karlovo→Moráň around 17:00 (61200 s after midnight)."""
    st = FakeStopTimes()
    # 17:00 = 61200. Generate trips that cross the blocked edge during the horizon.
    base = 61200
    for i in range(40):
        # Staggered every 90 s so a 10–30 min block holds a queue.
        dep = base + i * 90
        # Karlovo → Moráň (200 m) ~ 60 s, then Moráň → Downstream ~ 60 s.
        st.add_trip(
            f"22_{1000 + i}_261209",
            [
                (1, "U237Z1P", dep - 30, dep),
                (2, "U237Z4P", dep + 60, dep + 75),
                (3, "U999Z1P", dep + 135, dep + 150),
            ],
        )
    # Opposite direction: should keep moving when only Karlovo→Moráň is blocked.
    for i in range(8):
        dep = base + i * 180
        st.add_trip(
            f"22_{2000 + i}_261209",
            [
                (1, "U237Z4P", dep - 30, dep),
                (2, "U237Z1P", dep + 60, dep + 75),
            ],
        )
    # Single-line Čechův → Malostranská (lighter).
    for i in range(6):
        dep = base + i * 480
        st.add_trip(
            f"17_{3000 + i}_261209",
            [
                (1, "U68Z1P", dep - 30, dep),
                (2, "U360Z1P", dep + 90, dep + 105),
            ],
        )
    return st


@pytest.fixture
def t0_epoch() -> int:
    return T0_EPOCH
