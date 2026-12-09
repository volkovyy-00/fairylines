"""Unit tests for monitor.stats (lead + jams_per_day counters)."""

from __future__ import annotations

from monitor.stats import compute_stats, is_owner_jam, median, severity_sort_key


def test_is_owner_requires_floor_major():
    assert is_owner_jam({"part_of": None, "severity": "major"})
    assert is_owner_jam({"part_of": None, "severity": "critical"})
    assert not is_owner_jam({"part_of": None, "severity": "minor"})
    assert not is_owner_jam({"part_of": "X>Y@20261202T090000Z", "severity": "critical"})


def test_severity_order_level_then_score_then_t_start():
    rows = [
        {"severity": "major", "severity_score": 10, "t_start": "2026-12-02T10:00:00+01:00"},
        {"severity": "critical", "severity_score": 1, "t_start": "2026-12-02T11:00:00+01:00"},
        {"severity": "major", "severity_score": 20, "t_start": "2026-12-02T09:00:00+01:00"},
        {"severity": "major", "severity_score": 20, "t_start": "2026-12-02T08:00:00+01:00"},
    ]
    ordered = sorted(rows, key=severity_sort_key)
    assert ordered[0]["severity"] == "critical"
    assert ordered[1]["t_start"].startswith("2026-12-02T08")
    assert ordered[2]["t_start"].startswith("2026-12-02T09")


def test_compute_stats_excludes_outcome_r_from_lead():
    rows = [
        {
            "day": "2026-12-02",
            "part_of": None,
            "severity": "major",
            "lead_outcome": "A",
            "lead_min": 4,
        },
        {
            "day": "2026-12-02",
            "part_of": None,
            "severity": "major",
            "lead_outcome": "R",
            "lead_min": None,
        },
        {
            "day": "2026-12-02",
            "part_of": "owner",
            "severity": "minor",
            "lead_outcome": "B",
            "lead_min": -1,
        },
        {
            "day": "2026-12-03",
            "part_of": None,
            "severity": "major",
            "lead_outcome": "C",
            "lead_min": None,
        },
    ]
    stats = compute_stats(rows, fully_recorded_days={"2026-12-02", "2026-12-03"})
    assert stats["lead"]["n_jams"] == 4
    assert stats["lead"]["n_with_alert"] == 2  # A and B only
    assert stats["lead"]["median_min"] == median([4, -1])
    # day 2026-12-02: two owner majors (A and R); day 2026-12-03: one owner (C)
    assert stats["jams_per_day"][0]["owners"] == 2
    assert stats["jams_per_day_max"] == 2
    assert stats["stale_days"] == []
