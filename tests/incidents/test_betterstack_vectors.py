"""Acceptance vectors from contracts/betterstack.md §5.1 and component 7.5."""

from __future__ import annotations

import json
import time

from monitor.incidents import admin, state, writer
from tests.incidents.conftest import owner_rec, sample_jam, write_jam

T0 = int(time.time())


def _creates(fake) -> list:
    return [c for c in fake.calls if c[0] == "POST" and c[1].rstrip("/").endswith("/api/v6/incidents")]


def _resolves(fake) -> list:
    return [c for c in fake.calls if c[0] == "POST" and "/resolve" in c[1]]


def test_dry_run_zero_http_kind_dry_run(data_dir, fake_bs, monkeypatch):
    monkeypatch.setenv("BETTERSTACK_DRY_RUN", "true")
    jam_id = "SYNA>SYNB@20261202T090000Z"
    write_jam(data_dir, sample_jam(jam_id))
    writer.process_tick(
        [],
        {jam_id: owner_rec(jam_id)},
        T0,
        True,
    )
    assert _creates(fake_bs) == []
    entry = state.get(jam_id)
    assert entry is not None
    assert entry["state"] == "dry_run"
    jam = json.loads((data_dir / "derived" / "jams" / f"{jam_id}.json").read_text())
    assert jam["kind"] == "dry_run"
    assert jam["messages"]
    assert jam["messages"][-1]["sent"] is False


def test_autopost_false_blocks_live_allows_replay(data_dir, fake_bs, monkeypatch):
    monkeypatch.setenv("BETTERSTACK_AUTOPOST", "false")
    jam_id = "SYNA>SYNB@20261202T090000Z"
    write_jam(data_dir, sample_jam(jam_id, mode="replay"))
    writer.process_tick([], {jam_id: owner_rec(jam_id)}, T0, True)
    assert state.get(jam_id) is None
    assert _creates(fake_bs) == []

    status, body = admin.replay_post(jam_id)
    assert status == 200
    assert body["state"] == "resolved"
    assert body["incident_id"]
    assert len(_creates(fake_bs)) == 1
    assert len(_resolves(fake_bs)) == 1


def test_ten_repeated_incident_and_restart_one_create(data_dir, fake_bs):
    jam_id = "SYNA>SYNB@20261202T090000Z"
    write_jam(data_dir, sample_jam(jam_id))
    jams = {jam_id: owner_rec(jam_id)}
    for _ in range(5):
        writer.process_tick([], jams, T0, True)
    assert len(_creates(fake_bs)) == 1
    # simulate restart
    state.load()
    writer.start()
    for _ in range(5):
        writer.process_tick([], jams, T0 + 10, True)
    assert len(_creates(fake_bs)) == 1
    assert state.get(jam_id)["state"] == "open"


def test_synthetic_eight_jam_vector_one_create(data_dir, fake_bs):
    """betterstack.md §5.1 test vector 1: detector sets part_of; writer creates once."""
    j1 = "SYNA>SYNB@20261202T090000Z"
    others = [
        ("SYNC>SYNA@20261202T090300Z", "SYN_C_NAME", "SYN_A_NAME", "minor", 1),
        ("SYNA>SYND@20261202T090600Z", "SYN_A_NAME", "SYN_D_NAME", "major", 2),
        ("SYNE>SYNA@20261202T091000Z", "SYN_E_NAME", "SYN_A_NAME", "minor", 1),
        ("SYNA>SYNF@20261202T091400Z", "SYN_A_NAME", "SYN_F_NAME", "critical", 5),
        ("SYNG>SYNA@20261202T091800Z", "SYN_G_NAME", "SYN_A_NAME", "major", 3),
        ("SYNA>SYNH@20261202T092300Z", "SYN_A_NAME", "SYN_H_NAME", "minor", 1),
        ("SYNI>SYNA@20261202T092800Z", "SYN_I_NAME", "SYN_A_NAME", "major", 2),
    ]
    write_jam(data_dir, sample_jam(j1, from_name="SYN_A_NAME", to_name="SYN_B_NAME"))
    jams = {j1: owner_rec(j1, from_name="SYN_A_NAME", to_name="SYN_B_NAME")}
    writer.process_tick([], jams, T0, True)
    assert len(_creates(fake_bs)) == 1

    for jam_id, fr, to, level, nq in others:
        write_jam(
            data_dir,
            sample_jam(jam_id, from_name=fr, to_name=to, level=level, n_queued=nq),
        )
        jams[jam_id] = owner_rec(
            jam_id,
            from_name=fr,
            to_name=to,
            level=level,
            n_queued=nq,
            part_of=j1,
            owner=False,
        )
        writer.process_tick([], jams, T0 + 60, True)

    assert len(_creates(fake_bs)) == 1
    assert state.create_count_in_window(T0 + 60) == 1
    assert sum(1 for r in jams.values() if r.get("part_of") == j1) == 7
    # resolve 600 s after owner CLEARED
    jams[j1] = owner_rec(j1, cleared_ts=T0 + 1000)
    writer.process_tick([], jams, T0 + 1000 + 599, True)
    assert len(_resolves(fake_bs)) == 0
    writer.process_tick([], jams, T0 + 1000 + 600, True)
    assert len(_resolves(fake_bs)) == 1
    assert state.get(j1)["state"] == "resolved"


def test_window_vector(data_dir, fake_bs):
    """betterstack.md §5.1 test vector 2."""
    o = "SYNA>SYNB@20261202T090000Z"
    a = "SYNA>SYND@20261202T091000Z"
    b = "SYNE>SYNA@20261202T092000Z"
    write_jam(data_dir, sample_jam(o))
    write_jam(
        data_dir, sample_jam(a, from_name="SYN_A_NAME", to_name="SYN_D_NAME")
    )
    write_jam(
        data_dir, sample_jam(b, from_name="SYN_E_NAME", to_name="SYN_A_NAME")
    )
    c = T0 + 5000
    jams = {o: owner_rec(o)}
    writer.process_tick([], jams, T0, True)
    assert len(_creates(fake_bs)) == 1

    jams[o] = owner_rec(o, cleared_ts=c)
    # A at C+540 attaches (detector); no create
    jams[a] = owner_rec(
        a, from_name="SYN_A_NAME", to_name="SYN_D_NAME", part_of=o, owner=False
    )
    writer.process_tick([], jams, c + 540, True)
    assert len(_creates(fake_bs)) == 1

    writer.process_tick([], jams, c + 600, True)
    assert len(_resolves(fake_bs)) == 1
    assert state.get(o)["state"] == "resolved"

    # B at C+660 is a new owner
    jams[b] = owner_rec(b, from_name="SYN_E_NAME", to_name="SYN_A_NAME")
    writer.process_tick([], jams, c + 660, True)
    assert len(_creates(fake_bs)) == 2
    assert state.create_count_in_window() == 2
    assert jams[a]["part_of"] == o


def test_owner_restart_vector(data_dir, fake_bs):
    """betterstack.md §5.1 test vector 3."""
    o = "SYNA>SYNB@20261202T090000Z"
    write_jam(data_dir, sample_jam(o))
    c = T0 + 8000
    jams = {o: owner_rec(o)}
    writer.process_tick([], jams, T0, True)
    assert len(_creates(fake_bs)) == 1
    iid = state.get(o)["incident_id"]

    jams[o] = owner_rec(o, cleared_ts=c)
    # restart inside window: cleared_ts back to None, same jam_id
    jams[o] = owner_rec(o, cleared_ts=None)
    writer.process_tick([], jams, c + 300, True)
    assert len(_creates(fake_bs)) == 1
    assert len(_resolves(fake_bs)) == 0
    assert state.get(o)["incident_id"] == iid

    # no resolve at C+600 while open again
    writer.process_tick([], jams, c + 600, True)
    assert len(_resolves(fake_bs)) == 0

    c2 = c + 900
    jams[o] = owner_rec(o, cleared_ts=c2)
    writer.process_tick([], jams, c2 + 600, True)
    assert len(_resolves(fake_bs)) == 1
    assert state.get(o)["state"] == "resolved"


def test_part_of_jam_zero_http(data_dir, fake_bs):
    owner = "SYNA>SYNB@20261202T090000Z"
    child = "SYNC>SYNA@20261202T090100Z"
    write_jam(data_dir, sample_jam(owner))
    write_jam(
        data_dir,
        sample_jam(child, from_name="SYN_C_NAME", to_name="SYN_A_NAME", level="critical", n_queued=5),
    )
    jams = {
        owner: owner_rec(owner),
        child: owner_rec(child, part_of=owner, owner=False, level="critical", n_queued=5),
    }
    writer.process_tick([], jams, T0, True)
    n = len(_creates(fake_bs))
    # growth on attached jam
    jams[child]["n_queued"] = 9
    writer.process_tick(
        [{"type": "jam", "data": {"type": "growing", "jam_id": child}}],
        jams,
        T0 + 30,
        True,
    )
    assert len(_creates(fake_bs)) == n
    assert state.get(child) is None


def test_breaker_seventh_create_suppressed_until_resume(data_dir, fake_bs, monkeypatch):
    # Raise max_open so the breaker (6/60min) is the limit under test, not max_open=3.
    monkeypatch.setenv("BETTERSTACK_MAX_OPEN", "20")
    for i in range(6):
        jam_id = f"SYN{i}>SYNX@20261202T09000{i}Z"
        write_jam(
            data_dir,
            sample_jam(
                jam_id,
                from_name=f"SYN_{i}_NAME",
                to_name="SYN_X_NAME",
            ),
        )
        writer.process_tick(
            [],
            {
                jam_id: owner_rec(
                    jam_id, from_name=f"SYN_{i}_NAME", to_name="SYN_X_NAME"
                )
            },
            T0 + i,
            True,
        )
    assert len(_creates(fake_bs)) == 6
    assert state.breaker_tripped() is True

    jam_id = "SYN6>SYNX@20261202T090006Z"
    write_jam(
        data_dir, sample_jam(jam_id, from_name="SYN_6_NAME", to_name="SYN_X_NAME")
    )
    writer.process_tick(
        [],
        {jam_id: owner_rec(jam_id, from_name="SYN_6_NAME", to_name="SYN_X_NAME")},
        T0 + 6,
        True,
    )
    assert len(_creates(fake_bs)) == 6
    assert state.get(jam_id)["state"] == "suppressed"
    assert state.get(jam_id)["reason"] == "breaker"

    admin.resume()
    assert state.breaker_tripped() is False
    writer.process_tick(
        [],
        {jam_id: owner_rec(jam_id, from_name="SYN_6_NAME", to_name="SYN_X_NAME")},
        T0 + 7,
        True,
    )
    assert len(_creates(fake_bs)) == 7
    assert state.get(jam_id)["state"] == "open"


def test_http_500_yields_failed_kind(data_dir, fake_bs):
    fake_bs.create_status = 500
    jam_id = "SYNA>SYNB@20261202T090000Z"
    write_jam(data_dir, sample_jam(jam_id))
    writer.process_tick([], {jam_id: owner_rec(jam_id)}, T0, True)
    entry = state.get(jam_id)
    assert entry["state"] == "failed"
    jam = json.loads((data_dir / "derived" / "jams" / f"{jam_id}.json").read_text())
    assert jam["kind"] == "failed"
    assert "HTTP 500" in (jam["betterstack"]["error"] or "")


def test_create_body_has_name_and_requester_email(data_dir, fake_bs):
    jam_id = "SYNA>SYNB@20261202T090000Z"
    write_jam(data_dir, sample_jam(jam_id))
    writer.process_tick([], {jam_id: owner_rec(jam_id)}, T0, True)
    body = _creates(fake_bs)[0][2]
    assert body["name"].startswith("Tram jam:")
    assert body["requester_email"] == "demo@example.com"
    assert body["call"] is False
    assert body["sms"] is False
    assert body["push"] is False
    assert body["critical_alert"] is False


def test_rehearsal_replay_post_does_not_persist(data_dir, fake_bs, monkeypatch):
    """Kickoff §3.7: rehearsal returns entry, does not save state/featured/jam."""
    monkeypatch.setenv("BETTERSTACK_REHEARSAL", "true")
    jam_id = "SYNA>SYNB@20261202T090000Z"
    write_jam(data_dir, sample_jam(jam_id, mode="replay"))
    before = (data_dir / "derived" / "jams" / f"{jam_id}.json").read_text()
    status, body = admin.replay_post(jam_id)
    assert status == 200
    assert body.get("incident_id")
    assert body.get("state") == "resolved"
    assert body.get("responses")
    assert state.get(jam_id) is None
    assert not (data_dir / "derived" / "featured.json").exists()
    after = (data_dir / "derived" / "jams" / f"{jam_id}.json").read_text()
    assert after == before
    # create+resolve still happened against the API
    assert len(_creates(fake_bs)) == 1
    assert len(_resolves(fake_bs)) == 1
    create_body = _creates(fake_bs)[0][2]
    assert create_body["name"].startswith("[TEST]")


def test_replay_idempotent_dry_run_then_real(data_dir, fake_bs, monkeypatch):
    jam_id = "SYNA>SYNB@20261202T090000Z"
    write_jam(data_dir, sample_jam(jam_id, mode="replay"))
    monkeypatch.setenv("BETTERSTACK_DRY_RUN", "true")
    status, body = admin.replay_post(jam_id)
    assert status == 200
    assert body["state"] == "dry_run"
    assert _creates(fake_bs) == []

    monkeypatch.setenv("BETTERSTACK_DRY_RUN", "false")
    status, body = admin.replay_post(jam_id)
    assert status == 200
    assert body["state"] == "resolved"
    assert len(_creates(fake_bs)) == 1
    featured = json.loads((data_dir / "derived" / "featured.json").read_text())
    assert featured["jam_id"] == jam_id


def test_pause_and_stats_block(data_dir, fake_bs):
    assert admin.stats_block()["paused"] is False
    assert admin.pause() == {"paused": True, "breaker_tripped": False}
    jam_id = "SYNA>SYNB@20261202T090000Z"
    write_jam(data_dir, sample_jam(jam_id))
    writer.process_tick([], {jam_id: owner_rec(jam_id)}, T0, True)
    assert state.get(jam_id)["state"] == "suppressed"
    assert state.get(jam_id)["reason"] == "pause"
    assert admin.resume() == {"paused": False, "breaker_tripped": False}
    writer.process_tick([], {jam_id: owner_rec(jam_id)}, T0 + 1, True)
    assert state.get(jam_id)["state"] == "open"
    sb = admin.stats_block()
    assert sb["open_n"] == 1
    assert sb["autopost"] is True
    assert sb["dry_run"] is False
