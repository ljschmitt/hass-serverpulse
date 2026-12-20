import asyncio
from unittest.mock import MagicMock

from test_monitor import FAIL, NOW, OK, active, pop

from custom_components.serverpulse import runtime as main


def test_staggered_references(m):
    a, b, p = [active(m, i) for i in [6, 7, 0]]
    m.record(a, FAIL, NOW)
    m.record(b, FAIL, NOW + 9)
    m.record(p, FAIL, NOW + 10)
    m.record(a, FAIL, NOW + 60)
    m.record(p, FAIL, NOW + 61)
    assert not pop(m)
    m.record(b, FAIL, NOW + 69)
    m.record(p, FAIL, NOW + 70)
    assert len(pop(m)) == 1 and m.data["site"]
    m.save(dict(b, enabled=False))
    m.tick(NOW + 71)
    assert not m.data["site"] and not p["hold"]


def test_pause_and_silent(m):
    t = active(m)
    t["receiver"] = []
    m.record(t, FAIL, NOW)
    m.record(t, FAIL, NOW + 60)
    assert t["alarm"] and not pop(m)
    m.save(dict(t, enabled=False))
    m.save(dict(m.targets[t["id"]], enabled=True))
    assert m.history(t["id"])["counts"]["Pause"] == 1


def test_reminders(m):
    t = active(m)
    m.record(t, FAIL, NOW)
    m.record(t, FAIL, NOW + 60)
    assert len(pop(m)) == 1
    m.record(t, FAIL, NOW + 86400)
    assert not pop(m)
    m.record(t, FAIL, NOW + 86460)
    assert "Erinnerung" in pop(m)[0]["title"]


async def test_simulated_day(m, monkeypatch):
    # Virtual clock, no network, no disk. This cannot replace the hardware soak test.
    rt = main.Runtime(m, None)
    t = active(m)
    for i in range(19):
        m.save(dict(t, id=None, name=str(i)))

    async def simulate(target):
        if target["name"] == "Plesk":
            await asyncio.sleep(0)
        return OK

    monkeypatch.setattr(main, "probe", simulate)
    clock = MagicMock()
    monkeypatch.setattr(main, "time", clock)
    for minute in range(1440):
        ts = NOW + minute * 60
        clock.time.return_value = ts
        rt.schedule(ts)
        await asyncio.gather(*rt.running.values())
    assert m.rows("SELECT count(*) n FROM samples")[0]["n"] == 28800
    assert all(
        m.history(x)["counts"] == {"Erfolg": 1440}
        for x in m.targets
        if m.targets[x]["enabled"]
    )
    assert not pop(m)
