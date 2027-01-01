import pytest
from conftest import PHONE, SEEDS, FakeHA
from test_monitor import FAIL, NOW, OK, active

from custom_components.serverpulse.model import Monitor
from custom_components.serverpulse.runtime import Runtime


@pytest.mark.parametrize("change", [{"kind": "web"}, {"url": "https://example.net/"}])
def test_new_series_preserves_windows_and_old_measurements(tmp_path, change):
    path = tmp_path / "test.sqlite"
    m = Monitor(path, SEEDS, PHONE)
    t = active(m)
    key = t["id"]
    m.record(t, OK, NOW)
    m.schedule(key, False, NOW, NOW + 180)
    m.schedule(key, False, NOW + 600, NOW + 700)
    m.save(dict(t, **change))
    m.commit()
    m.db.close()
    m = Monitor(path)
    t = m.targets[key]
    assert len(t["maintenance"]) == 2
    for now in (NOW + 60, NOW + 120):
        m.record(t, FAIL, now)
    assert not t["alarm"] and not m.rows("SELECT * FROM queue")
    assert m.history(key)["availability"] is None
    m.tick(NOW + 180)
    m.record(t, FAIL, NOW + 180)
    assert m.history(key)["availability"] == 0
    assert [s["previous"] for s in m.history(key)["samples"]] == [0, 0, 0, 1]
    m.save(dict(t, name="New name"))
    assert m.history(key)["counts"] == {"Wartung": 2, "Fehler": 1}
    m.delete(key)
    assert not m.rows("SELECT * FROM samples")
    m.db.close()


@pytest.mark.parametrize("result, title", [(OK, "Entwarnung"), (FAIL, "Störung")])
async def test_queue_waits_for_current_result(m, monkeypatch, result, title):
    clock = [NOW]
    monkeypatch.setattr("time.time", lambda: clock[0])
    ha = FakeHA()
    ha.receivers = [PHONE]
    rt = Runtime(m, ha)
    t = active(m)
    for now in (NOW, NOW + 60):
        m.record(t, FAIL, now)
    m.schedule(t["id"], False, NOW + 70, NOW + 180)
    clock[0] += 120
    m.record(t, OK, clock[0])
    await rt.dispatch()
    clock[0] += 60
    await rt.dispatch()
    m.tick(clock[0])
    m.record(t, OK, clock[0] - 1)
    await rt.dispatch()
    assert not ha.sent
    m.record(t, result, clock[0])
    await rt.dispatch()
    await rt.dispatch()
    assert len(ha.sent) == 1 and ha.sent[0][1].startswith(title)


async def test_history_capacity_and_oldest(m):
    rt = Runtime(m, FakeHA())
    assert (await rt.action("state", {}))["storage"]["capacity_days"] is None
    m.update_settings(dict(m.settings, limit_mb=8))
    t = active(m)
    t["interval"] = 10
    m.record(t, OK, NOW)
    info = (await rt.action("state", {}))["storage"]
    assert info["oldest"] == NOW
    assert 0 < info["capacity_days"] < m.settings["retention"]
