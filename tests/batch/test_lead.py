"""Lead matching outcomes A/B/R/C/D (detector.yaml lead)."""

from __future__ import annotations

from monitor.batch import compute_official


def _jam(**kwargs):
    base = {
        "jam_key": "U1Z1P>U2Z1P",
        "from_name": "Alpha",
        "to_name": "Beta",
        "t_start_epoch": 1_000_000,
        "t_detect_epoch": 1_000_240,
        "lines": ["22"],
        "stop_ids": ["U1Z1P", "U2Z1P"],
    }
    base.update(kwargs)
    return base


def test_outcome_c_no_alert():
    official = compute_official(
        _jam(),
        alerts=[],
        gaps=[],
        first_ts_epoch=900_000,
        t_clear_epoch=1_001_000,
    )
    assert official["outcome"] == "C"
    assert official["match"] is None
    assert official["alert_id"] is None
    assert official["alert_start"] is None


def test_outcome_d_gap_in_window():
    gaps = [{"from": "1970-01-12T13:50:00+00:00", "to": "1970-01-12T14:00:00+00:00"}]
    # epoch 1_000_000 ≈ 1970-01-12T13:46:40Z; window after clear extends +3600
    official = compute_official(
        _jam(),
        alerts=[
            {
                "alert_id": "a1",
                "snapshot_ts": 1_000_300,
                "header": "Alpha delay",
                "route_ids": [],
                "stop_ids": [],
                "start": 1_000_000,
            }
        ],
        gaps=gaps,
        first_ts_epoch=900_000,
        t_clear_epoch=1_001_000,
    )
    assert official["outcome"] == "D"
    assert official["match"] is None


def test_outcome_a_stop_match_positive_lead():
    # first_seen - t_detect - 60 = lead_s; need lead_min >= 1
    # first_seen = 1_000_240 + 60 + 120 = 1_000_420 -> lead_s=120 -> lead_min=2
    alerts = [
        {
            "alert_id": "a-stop",
            "snapshot_ts": 1_000_420,
            "header": "Tram jam near Alpha",
            "route_ids": ["L22"],
            "stop_ids": [],
            "start": 1_000_400,
        }
    ]
    official = compute_official(
        _jam(),
        alerts=alerts,
        gaps=[],
        first_ts_epoch=900_000,
        t_clear_epoch=1_001_000,
    )
    assert official["outcome"] == "A"
    assert official["match"] == "stop"
    assert official["lead_min"] == 2
    assert official["lead_s"] == 120
    assert official["alert_id"] == "a-stop"
    assert official["alert_start"] == 1_000_400


def test_outcome_b_stop_match_feed_first():
    # first_seen before detect -> negative lead
    alerts = [
        {
            "alert_id": "a-early",
            "snapshot_ts": 999_900,
            "header": "Alpha",
            "route_ids": [],
            "stop_ids": ["U1Z1P"],
            "start": 999_800,
        },
        {
            "alert_id": "a-early",
            "snapshot_ts": 1_000_100,  # later version inside window
            "header": "Alpha",
            "route_ids": [],
            "stop_ids": ["U1Z1P"],
            "start": 999_800,
        },
    ]
    official = compute_official(
        _jam(),
        alerts=alerts,
        gaps=[],
        first_ts_epoch=900_000,
        t_clear_epoch=1_001_000,
    )
    assert official["outcome"] == "B"
    assert official["match"] == "stop"
    assert official["lead_min"] is not None and official["lead_min"] < 1


def test_outcome_r_line_match_only():
    alerts = [
        {
            "alert_id": "a-line",
            "snapshot_ts": 1_000_300,
            "header": "Network delays elsewhere",
            "route_ids": ["L22", "L18"],
            "stop_ids": [],
            "start": 1_000_200,
        }
    ]
    official = compute_official(
        _jam(),
        alerts=alerts,
        gaps=[],
        first_ts_epoch=900_000,
        t_clear_epoch=1_001_000,
    )
    assert official["outcome"] == "R"
    assert official["match"] == "line"
    assert official["lead_s"] is None
    assert official["lead_min"] is None
    assert official["alert_id"] == "a-line"
    assert official["alert_start"] == 1_000_200


def test_stop_match_beats_line_match():
    alerts = [
        {
            "alert_id": "line-first",
            "snapshot_ts": 1_000_250,
            "header": "general",
            "route_ids": ["L22"],
            "stop_ids": [],
            "start": None,
        },
        {
            "alert_id": "stop-later",
            "snapshot_ts": 1_000_400,
            "header": "Beta closed",
            "route_ids": ["L9"],
            "stop_ids": [],
            "start": 1_000_350,
        },
    ]
    official = compute_official(
        _jam(),
        alerts=alerts,
        gaps=[],
        first_ts_epoch=900_000,
        t_clear_epoch=1_001_000,
    )
    assert official["outcome"] in ("A", "B")
    assert official["match"] == "stop"
    assert official["alert_id"] == "stop-later"


def test_diacritic_insensitive_stop_match():
    alerts = [
        {
            "alert_id": "dia",
            "snapshot_ts": 1_000_400,
            "header": "Zpoždění u náměstí Alpha",
            "route_ids": [],
            "stop_ids": [],
            "start": None,
        }
    ]
    official = compute_official(
        _jam(from_name="náměstí Alpha"),
        alerts=alerts,
        gaps=[],
        first_ts_epoch=900_000,
        t_clear_epoch=1_001_000,
    )
    assert official["match"] == "stop"
