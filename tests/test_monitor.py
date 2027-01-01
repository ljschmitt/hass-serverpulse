import asyncio
import json
import shutil
import time
from unittest.mock import AsyncMock

import pytest
from conftest import PHONE, SEEDS, FakeHA

from custom_components.serverpulse import runtime as main
from custom_components.serverpulse.model import Monitor
from custom_components.serverpulse.probe import evaluate
from custom_components.serverpulse.runtime import Runtime

OK = {"error": "", "ms": 240, "code": 200, "ip": None, "days": 80}
FAIL = {
    "error": "Zeitüberschreitung",
    "ms": 10000,
    "code": None,
    "ip": None,
    "days": None,
}
NOW = 2000000000


def active(m, i=0):
    t = list(m.targets.values())[i]
    return m.targets[m.save(dict(t, enabled=True))]


def pop(m):
    rows = m.rows("SELECT * FROM queue")
    m.db.execute("DELETE FROM queue")
    return rows


def test_defaults(m):
    assert len(m.targets) == 8 and not any(
        t["enabled"] or t["group"] for t in m.targets.values()
    )
    assert all(t["receiver"] == [PHONE] for t in m.targets.values())
    assert {t["name"] for t in m.targets.values() if t["kind"] == "reference"} == {
        "Cloudflare",
        "Google",
    }
    assert not m.refs() and not pop(m)


def test_change(m):
    t = active(m)
    key = t["id"]
    m.save(dict(t, name="Umbenannt", group="Gruppe"))
    assert key == m.targets[key]["id"]
    with pytest.raises(ValueError):
        m.save(dict(t, marker=""))
    with pytest.raises(ValueError):
        m.save(dict(t, timeout=60))
    m.delete(key)
    assert key not in m.targets


def test_short_and_panel(m):
    panel = active(m)
    web = active(m, 1)
    for i, r in enumerate(
        [OK, FAIL, OK, FAIL, FAIL, dict(FAIL, error="DNS-Fehler"), OK]
    ):
        now = NOW + i * 60
        m.record(panel, r, now)
        m.record(web, OK, now)
        q = pop(m)
        if i == 4:
            assert len(q) == 1 and "Störung" in q[0]["title"]
        elif i == 6:
            assert (
                len(q) == 1
                and "Entwarnung" in q[0]["title"]
                and "3 Min." in q[0]["message"]
            )
        else:
            assert not q
    assert m.status(web, now) == "Verfügbar"
    assert panel["success"] == now
    assert len(m.history(panel["id"])["incidents"]) == 1
    assert m.status(panel, now + 180) == "Unbekannt"


def test_nextcloud(m):
    t = active(m, 5)
    normal = {"installed": True, "maintenance": False, "needsDbUpgrade": False}
    for diff, msg in [
        ({}, ""),
        ({"installed": False}, "nicht installiert"),
        ({"maintenance": True}, "Wartung"),
        ({"needsDbUpgrade": True}, "Datenbankupgrade"),
        ({"installed": 1}, "Unvollständig"),
    ]:
        result = evaluate(t, 200, json.dumps(normal | diff).encode())
        assert msg in result if msg else result == ""
    assert "Unvollständig" in evaluate(t, 200, b"{}")
    assert "Ungültig" in evaluate(t, 200, b"<html>not JSON</html>")


def test_warnings(m):
    t = active(m)
    seen = []
    for i, days in enumerate([14, 13, 13, 3, 2, 2, 90, 90]):
        m.record(t, dict(OK, days=days), NOW + i * 60)
        seen.extend(q["title"] for q in pop(m))
    assert len(seen) == 3 and "erneuert" in seen[-1]


def test_host_restart_with_healthy_references(m):
    a, b, panel, web, other = [active(m, i) for i in [6, 7, 0, 1, 2]]
    unavailable = dict(FAIL, error="HTTP 503", code=503)
    for i, (panel_result, web_result) in enumerate(
        [(OK, OK), (FAIL, FAIL), (FAIL, FAIL), (OK, unavailable), (OK, OK)]
    ):
        now = NOW + i * 60
        for t in (a, b, other):
            m.record(t, OK, now)
        m.record(panel, panel_result, now)
        m.record(web, web_result, now)
        assert not m.data["site"]
        messages = pop(m)
        if i == 2:
            assert [x["id"] for x in messages] == [panel["id"], web["id"]]
            assert all("Störung" in x["title"] for x in messages)
        elif i in (3, 4):
            (recovery,) = messages
            assert recovery["id"] == (panel if i == 3 else web)["id"]
            assert "Entwarnung" in recovery["title"]
        else:
            assert not messages
    for t, minutes in ((panel, 2), (web, 3)):
        (incident,) = m.history(t["id"])["incidents"]
        assert incident["end"] - incident["start"] == minutes * 60
        assert not incident["gap"]


def test_location(m):
    a, b, p, w = [active(m, i) for i in [6, 7, 0, 1]]
    for i in range(3):
        for t in (a, b, p, w):
            m.record(t, FAIL, NOW + i * 60)
        assert bool(m.data["site"]) == (i > 0)
    assert [x["id"] for x in pop(m)] == ["site"]
    m.record(a, OK, NOW + 180)
    assert not m.data["site"] and not p["hold"]
    assert len(pop(m)) == 1
    m.record(w, OK, NOW + 180)
    m.record(p, FAIL, NOW + 180)
    assert not pop(m)
    m.record(p, FAIL, NOW + 240)
    assert [x["id"] for x in pop(m)] == [p["id"]]
    assert m.history(w["id"])["availability"] == 100


async def test_location_with_push_offline(m):
    a, b, panel, web = [active(m, i) for i in [6, 7, 0, 1]]
    ha = FakeHA()
    rt = Runtime(m, ha)
    for i in range(3):
        for t in (a, b, panel, web):
            m.record(t, FAIL, NOW + i * 60)
    await rt.dispatch()
    await rt.dispatch()
    (pending,) = rt.state()["pending"]
    assert pending["tries"] == 1 and not ha.sent
    ha.receivers = [PHONE]
    for t in (a, b, web):
        m.record(t, OK, NOW + 180)
    m.record(panel, FAIL, NOW + 180)
    await rt.dispatch()
    assert [title for _, title, _ in ha.sent] == ["Standortprüfung"]
    assert "wieder erreichbar" in ha.sent[0][2]
    m.record(panel, FAIL, NOW + 240)
    await rt.dispatch()
    await rt.dispatch()
    assert len(ha.sent) == 2 and ha.sent[1][1] == "Störung · " + panel["name"]
    assert not rt.state()["pending"]
    assert not m.history(web["id"])["incidents"]


def test_maintenance(m):
    t = active(m)
    w = active(m, 1)
    t["group"] = w["group"] = "Test"
    m.schedule(t["id"], True, NOW, NOW + 120)
    assert m.maintenance(w, NOW)
    for i in range(4):
        m.tick(NOW + 60 * i)
        m.record(t, FAIL, NOW + 60 * i)
        assert bool(pop(m)) == (i == 3)
    assert m.history(t["id"])["counts"]["Wartung"] == 2


def test_restore(tmp_path):
    p = tmp_path / "original.sqlite"
    m = Monitor(p, SEEDS, PHONE)
    t = active(m)
    key = t["id"]
    m.record(t, FAIL, NOW)
    m.record(t, FAIL, NOW + 60)
    assert len(pop(m)) == 1
    m.commit()
    m.db.close()
    dest = tmp_path / "restore.sqlite"
    shutil.copyfile(p, dest)
    m = Monitor(dest)
    assert not pop(m)
    t = m.targets[key]
    assert t["alarm"] == NOW and t["receiver"] == [PHONE]
    m.record(t, OK, NOW + 500)
    q = pop(m)
    assert len(q) == 1 and "etwa" in q[0]["message"]
    assert m.history(key)["counts"]["Lücke"] == 1
    m.db.close()


def test_cleanup_respects_cutoffs_and_open_incidents(m):
    t = active(m)
    sample_limit = NOW - 30 * 86400
    incident_limit = NOW - 90 * 86400
    for ts in (sample_limit - 1, sample_limit):
        m.sample(t, ts, "Erfolg", OK)
    for end in (incident_limit - 1, incident_limit):
        m.incident(t["id"], end - 120, "Test")
        m.close(t["id"], end, False)
    m.incident("site", incident_limit - 3600, "Test")
    m.prune(NOW)
    assert m.rows("SELECT ts FROM samples") == [{"ts": sample_limit}]
    assert m.rows("SELECT end FROM incidents ORDER BY end") == [
        {"end": None},
        {"end": incident_limit},
    ]


def test_stats(m):
    t = active(m)
    assert m.history(t["id"])["availability"] is None
    for i, r in enumerate([OK] * 8 + [FAIL] * 2):
        m.record(t, r, NOW + i * 60)
    for cat in ["Wartung"] * 3 + ["Lücke"]:
        m.sample(t, NOW, cat, {})
    assert m.history(t["id"])["availability"] == 80
    m.prune(NOW + 31 * 86400)
    assert not m.history(t["id"])["counts"]
    assert m.history(t["id"])["incidents"]
    m.close(t["id"], NOW + 700, False)
    m.prune(NOW + 91 * 86400)
    assert not m.history(t["id"])["incidents"]


async def test_retry(m):
    t = active(m)
    ha = FakeHA()
    rt = Runtime(m, ha)
    m.record(t, FAIL, NOW)
    m.record(t, FAIL, NOW + 60)
    await rt.dispatch()
    await rt.dispatch()
    assert m.rows("SELECT tries FROM queue") == [{"tries": 1}]
    m.record(t, OK, NOW + 120)
    ha.receivers = [PHONE]
    ha.push = AsyncMock()
    await rt.dispatch()
    assert not pop(m)
    assert "Entwarnung" in ha.push.call_args.args[1]
    assert ha.push.await_count == 1


async def test_edit_while_first_check_is_running(m, monkeypatch):
    ha = FakeHA()
    ha.receivers = [PHONE]
    rt = Runtime(m, ha)
    target = active(m)
    key = target["id"]
    probe = AsyncMock(side_effect=[FAIL, OK])
    monkeypatch.setattr(main, "probe", probe)
    now = int(time.time())
    rt.schedule(now)
    await rt.action("save", dict(target, name="Edited"))
    await rt.running[key]
    assert m.targets[key]["last"] is None
    rt.schedule(now + 1)
    await rt.running[key]
    assert probe.await_count == 2
    assert m.history(key)["counts"] == {"Erfolg": 1}


async def test_scheduler(m, monkeypatch):
    rt = Runtime(m, None)
    event = asyncio.Event()
    calls = []

    async def simulate(t):
        calls.append(t["id"])
        if t["name"] == "Plesk":
            await event.wait()
        return OK

    monkeypatch.setattr(main, "probe", simulate)
    rt.schedule(NOW)
    assert not rt.running
    t = active(m)
    for i in range(19):
        m.save(dict(t, id=None, name=str(i)))
    now = int(time.time())
    rt.schedule(now)
    rt.schedule(now)
    await asyncio.sleep(0.05)
    assert len(set(calls)) == len(calls) == 20
    assert len(m.rows("SELECT * FROM samples")) == 19
    event.set()
    await asyncio.gather(*rt.running.values())
    assert len(m.rows("SELECT * FROM samples")) == 20
