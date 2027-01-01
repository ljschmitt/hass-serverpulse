"""Reproduce the file-enumeration race and exercise HA's backup callbacks."""

import asyncio
import tarfile
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from conftest import PHONE, SEEDS, FakeHA
from test_monitor import OK, active

from custom_components.serverpulse import backup, runtime, worker
from custom_components.serverpulse.const import DOMAIN
from custom_components.serverpulse.model import Monitor


def test_backup_can_open_journal_after_commit(tmp_path):
    path = tmp_path / "monitor.sqlite"
    monitor = Monitor(path, SEEDS, PHONE)
    try:
        monitor.db.execute("DELETE FROM state")
        files = list(tmp_path.iterdir())
        journal = tmp_path / "monitor.sqlite-journal"
        assert journal in files and journal.stat().st_size
        monitor.commit()
        with tarfile.open(tmp_path / "backup.tar", "w") as archive:
            for f in files:
                archive.add(f, f.name)
        assert journal.stat().st_size == 0
        monitor.db.execute("DELETE FROM state")
        monitor.db.rollback()
        assert monitor.db.execute("SELECT COUNT(*) FROM state").fetchone()[0] == 1
    finally:
        monitor.db.close()


async def test_live_backup_and_restore(tmp_path, monkeypatch):
    path = tmp_path / "monitor.sqlite"
    monitor = Monitor(path, SEEDS, PHONE)
    monitor.settings["limit_mb"] = 16
    monitor.commit()
    monitor.db.close()
    send = AsyncMock()
    fake = AsyncMock(return_value=OK)
    monkeypatch.setattr(runtime, "probe", fake)
    w = worker.Worker(path, tmp_path, PHONE, "UTC", [PHONE], send, lambda _: None)
    hass = SimpleNamespace(data={})
    await backup.async_pre_backup(hass)
    await backup.async_post_backup(hass)
    await w.start()
    hass.data[DOMAIN] = {"bridge": SimpleNamespace(stopped=False, worker=w)}

    async def request(action="state", **data):
        return await w.request(action, data, [PHONE], "UTC")

    try:
        key = (await request())["targets"][0]["id"]
        await backup.async_pre_backup(hass)
        await backup.async_pre_backup(hass)
        before = path.read_bytes()
        assert (await request())["backup_active"]
        assert not (await request("history", id=key))["samples"]
        with pytest.raises(ValueError, match="Sicherung"):
            await request("toggle", id=key)
        assert path.read_bytes() == before
        restored = tmp_path / "restored.sqlite"
        restored.write_bytes(before)
        copy = Monitor(restored)
        try:
            assert copy.db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            assert copy.settings["limit_mb"] == 16 and key in copy.targets
        finally:
            copy.db.close()
        await backup.async_post_backup(hass)
        await backup.async_post_backup(hass)
        assert not (await request())["backup_active"]
        await request("toggle", id=key)
        async with asyncio.timeout(4):
            while not (await request("history", id=key))["samples"]:
                await asyncio.sleep(0.05)
        assert path.read_bytes() != before
        send.assert_not_awaited()
        monkeypatch.setattr(worker, "BACKUP_TIMEOUT", 0.1)
        await backup.async_pre_backup(hass)
        async with asyncio.timeout(3):
            while (await request())["backup_active"]:
                await asyncio.sleep(0.05)
        await backup.async_pre_backup(hass)
    finally:
        await w.stop()
    await backup.async_post_backup(hass)
    assert not w.thread.is_alive()


@pytest.mark.parametrize("fail", [False, True])
async def test_inflight_probe_and_delivery_wait_for_backup(m, monkeypatch, fail):
    ha = FakeHA()
    rt = runtime.Runtime(m, ha)
    target = active(m)
    m.notify(None, "Site", "Test")
    m.commit()
    entered = asyncio.Event()
    sending = asyncio.Event()
    release = asyncio.Event()

    async def probe(_):
        entered.set()
        await release.wait()
        return OK

    async def push(*args):
        sending.set()
        await release.wait()
        if fail:
            raise RuntimeError

    monkeypatch.setattr(runtime, "probe", probe)
    ha.push = AsyncMock(side_effect=push)
    async with asyncio.timeout(3):
        probe_task = asyncio.create_task(rt.measure(target, ()))
        delivery = asyncio.create_task(rt.dispatch())
        await entered.wait()
        await sending.wait()
        rt.writable.clear()
        changes = m.db.total_changes
        release.set()
        await asyncio.sleep(0)
        assert not delivery.done() and not probe_task.done()
        assert m.db.total_changes == changes
        rt.writable.set()
        await asyncio.gather(probe_task, delivery)
        assert m.history(target["id"])["samples"]
        assert bool(m.rows("SELECT * FROM queue WHERE tries=1")) == fail
        ha.push.assert_awaited_once()
