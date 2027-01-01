import sqlite3

import pytest
from conftest import PHONE, SEEDS, FakeHA

from custom_components.serverpulse.model import Monitor
from custom_components.serverpulse.runtime import Runtime


def fill(m, n):
    key = next(iter(m.targets))
    m.db.executemany(
        "INSERT INTO samples VALUES(?,?,?,?,?,?,?,?)",
        ((key, i, "Erfolg", 100, 200, "203.0.113.1", 55, "") for i in range(n)),
    )
    m.commit()


def test_limit_and_reopen(tmp_path):
    path = tmp_path / "monitor.sqlite"
    m = Monitor(path, SEEDS, PHONE)
    m.update_settings(dict(m.settings, limit_mb=8))
    t = next(iter(m.targets.values()))
    m.incident(t["id"], 0, "Test")
    m.notify(t, "Test", "Test")
    for i in range(85000):
        m.sample(t, i, "Erfolg", {"code": 200, "ip": "203.0.113.1", "ms": 100})
    m.commit()
    assert 0 < m.db.execute("SELECT MIN(ts) FROM samples").fetchone()[0] < 84000
    assert m.history(t["id"])["samples"][0]["ts"] == 84999
    assert len(m.rows("SELECT * FROM queue")) == 1
    assert len(m.history(t["id"])["incidents"]) == 1
    assert path.stat().st_size == m.storage.info()["file_bytes"] <= 8_000_000
    m.db.close()
    m = Monitor(path)
    assert m.settings["limit_mb"] == 8
    assert 7_990_000 < m.storage.info()["limit_bytes"] <= 8_000_000
    with pytest.raises(sqlite3.OperationalError, match="full"):
        m.db.execute("INSERT INTO state VALUES(zeroblob(9000000))")
    assert path.stat().st_size <= 8_000_000
    assert m.db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    m.db.close()


def test_shrink_only_after_confirmation(tmp_path):
    path = tmp_path / "shrink.sqlite"
    m = Monitor(path, SEEDS, PHONE)
    fill(m, 80000)
    assert path.stat().st_size > 8_000_000
    m.incident("site", 1, "Site")
    m.close("site", 10, False)
    m.notify(None, "Site", "Test")
    m.commit()
    with pytest.raises(ValueError, match="bestätigen"):
        m.update_settings(dict(m.settings, limit_mb=8))
    assert m.settings["limit_mb"] == 160
    assert m.db.execute("SELECT count(*) FROM samples").fetchone()[0] == 80000
    m.update_settings(dict(m.settings, limit_mb=8, confirm_trim=True))
    m.commit()
    assert path.stat().st_size <= 8_000_000
    assert m.db.execute("SELECT MAX(ts) FROM samples").fetchone()[0] == 79999
    assert len(m.rows("SELECT * FROM incidents")) == 1
    assert len(m.rows("SELECT * FROM queue")) == 1
    assert m.db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    m.db.close()


def test_undersized_limit_protects_incidents(m):
    m.db.execute("INSERT INTO incidents VALUES('site',1,2,zeroblob(8100000),0)")
    fill(m, 100)
    with pytest.raises(ValueError, match="größeres Limit"):
        m.update_settings(dict(m.settings, limit_mb=8, confirm_trim=True))
    assert m.settings["limit_mb"] == 160
    assert len(m.rows("SELECT ts FROM samples")) == 100
    assert len(m.rows("SELECT id FROM incidents")) == 1


async def test_storage_settings_validation(m):
    ha = FakeHA()
    ha.receivers = [PHONE]
    rt = Runtime(m, ha)
    for value in (0, 7, True, 4097, "32", 10.1):
        with pytest.raises(ValueError, match="Speicherlimit"):
            await rt.action("settings", dict(m.settings, limit_mb=value))
    await rt.action("settings", dict(m.settings, limit_mb=75))
    legacy = dict(m.settings)
    del legacy["limit_mb"]
    await rt.action("settings", legacy)
    state = await rt.action("state", {})
    assert state["settings"]["limit_mb"] == 75
    assert 0 < state["storage"]["used_bytes"] <= state["storage"]["file_bytes"]
    assert 74_990_000 < state["storage"]["limit_bytes"] <= 75_000_000
