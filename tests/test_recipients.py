import json
import sqlite3
from unittest.mock import AsyncMock

import pytest
from conftest import PHONE, FakeHA
from test_monitor import FAIL, NOW, OK, active

from custom_components.serverpulse.model import Monitor
from custom_components.serverpulse.runtime import Runtime

TABLET = "mobile_app_lab_tablet"


def test_upgrade_preserves_state_and_retries(tmp_path, m):
    t = active(m)
    m.record(t, OK, NOW)
    m.settings["receiver"] = PHONE
    for item in m.targets.values():
        item["receiver"] = PHONE
    t["receiver"] = ""
    path = tmp_path / "old.sqlite"
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE state(data TEXT);
        CREATE TABLE queue(id TEXT, topic TEXT, receiver TEXT, title TEXT,
            message TEXT, tries INTEGER, due INTEGER, UNIQUE(id,topic));
    """)
    db.execute("INSERT INTO state VALUES(?)", (json.dumps(m.data),))
    db.execute(
        "INSERT INTO queue VALUES('site','incident',?,'Title','Body',3,42)", (PHONE,)
    )
    db.commit()
    db.close()
    for _ in range(2):
        upgraded = Monitor(path)
        assert upgraded.settings["receiver"] == [PHONE]
        assert upgraded.targets[t["id"]]["receiver"] == []
        assert upgraded.targets[t["id"]]["last"] == NOW
        assert upgraded.rows("SELECT receiver,tries,due FROM queue") == [
            {"receiver": PHONE, "tries": 3, "due": 42}
        ]
        upgraded.commit()
        upgraded.db.close()


async def test_failure_retries_only_failed_device(m):
    ha = FakeHA()
    ha.receivers = [PHONE, TABLET]
    rt = Runtime(m, ha)
    t = active(m)
    await rt.action("save", dict(t, receiver=[TABLET, PHONE, PHONE]))
    t = m.targets[t["id"]]
    m.record(t, FAIL, NOW)
    m.record(t, FAIL, NOW + 60)
    ha.receivers = [PHONE]
    await rt.dispatch()
    assert [r[0] for r in ha.sent] == [PHONE]
    pending = rt.state()["pending"]
    assert len(pending) == 1 and pending[0]["receiver"] == TABLET
    assert pending[0]["tries"] == 1
    ha.receivers.append(TABLET)
    m.db.execute("UPDATE queue SET due=0")
    await rt.dispatch()
    assert [r[0] for r in ha.sent] == [PHONE, TABLET]
    m.record(t, OK, NOW + 120)
    await rt.dispatch()
    assert [r[0] for r in ha.sent[2:]] == [TABLET, PHONE]
    assert not rt.state()["pending"]


async def test_site_bulk_and_opt_out(m):
    ha = FakeHA()
    ha.receivers = [PHONE, TABLET]
    rt = Runtime(m, ha)
    t = active(m)
    await rt.action("settings", dict(m.settings, receiver=[PHONE, TABLET]))
    assert t["receiver"] == [PHONE]
    m.notify(None, "Site", "Check")
    m.notify(t, "Service", "Check")
    assert len(rt.state()["pending"]) == 3
    await rt.action("settings", dict(m.settings, receiver=[TABLET], apply_all=True))
    assert t["receiver"] == [TABLET]
    await rt.dispatch()
    assert ha.sent == [(TABLET, "Site", "Check")]
    await rt.action("settings", dict(m.settings, receiver=[], apply_all=True))
    m.notify(None, "Site", "Check")
    m.notify(t, "Service", "Check")
    assert not rt.state()["pending"]


async def test_test_message_partial_failure(m):
    ha = FakeHA()
    ha.receivers = [PHONE, TABLET]
    ha.push = AsyncMock(side_effect=[RuntimeError(), None])
    rt = Runtime(m, ha)
    result = await rt.action("push", {"receiver": [TABLET, PHONE, TABLET]})
    assert result == {"failed": [TABLET]}
    assert [c.args[0] for c in ha.push.await_args_list] == [TABLET, PHONE]
    assert not rt.state()["pending"]


@pytest.mark.parametrize(
    "invalid",
    [[PHONE, "notify.other"], [PHONE, "mobile_app_unknown"], [None], None, {}, 1],
)
async def test_invalid_selection_rejected_before_delivery(m, invalid):
    ha = FakeHA()
    ha.receivers = [PHONE]
    rt = Runtime(m, ha)
    with pytest.raises(ValueError):
        await rt.action("push", {"receiver": invalid})
    with pytest.raises(ValueError):
        await rt.action("settings", dict(m.settings, receiver=invalid, apply_all=True))
    assert not ha.sent and m.settings["receiver"] == [PHONE]
