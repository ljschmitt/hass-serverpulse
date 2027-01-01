"""Own the SQLite connection and network probes on one separate event loop."""

import asyncio
import copy
import logging
import threading
import time
from concurrent.futures import Future
from pathlib import Path

from .model import Monitor
from .profile import load_profile
from .runtime import Runtime

_LOGGER = logging.getLogger(__name__)
BACKUP_TIMEOUT = 15 * 60


class Worker:
    def __init__(self, path, config_dir, receiver, zone, receivers, push, publish):
        self.path = path
        self.config_dir = config_dir
        self.receiver = receiver
        self.zone = zone
        self.receivers = receivers
        self.ready = True
        self.send = push
        self.publish = publish
        self.started = Future()
        self._backup_timer = None
        self.owner = asyncio.get_running_loop()
        self.thread = threading.Thread(
            target=self._run, name="serverpulse", daemon=True
        )

    def _run(self):
        try:
            asyncio.run(self._serve())
        except Exception:  # noqa: BLE001 - resolve startup even when the thread fails, never log secrets
            if not self.started.done():
                self.started.set_exception(
                    RuntimeError(
                        "ServerPulse konnte nicht starten. Lokales Profil und Datenbank prüfen."
                    )
                )
            else:
                _LOGGER.error("ServerPulse wurde unerwartet beendet")

    async def start(self):
        self.thread.start()
        await asyncio.wrap_future(self.started)

    async def _serve(self):
        self.loop = asyncio.get_running_loop()
        self.shutdown = asyncio.Event()
        path = Path(self.path)
        path.parent.mkdir(parents=True, exist_ok=True)
        seeds, _ = load_profile(self.config_dir) if not path.exists() else ([], None)
        m = Monitor(path, seeds, self.receiver)
        rt = self.runtime = Runtime(m, self)
        jobs = []
        try:
            rt.cleanup()
            self.last_snapshot = None
            self.snapshot()
            self.started.set_result(True)
            for name, func, delay in (
                ("Prüfung", self.tick, 0.5),
                ("Benachrichtigung", rt.dispatch, 3),
                ("Datenpflege", rt.cleanup, 3600),
            ):
                jobs.append(asyncio.create_task(rt.loop(name, func, delay)))
            await self.shutdown.wait()
        finally:
            jobs.extend(rt.running.values())
            for job in jobs:
                job.cancel()
            await asyncio.gather(*jobs, return_exceptions=True)
            if self._backup_timer is not None:
                self._backup_timer.cancel()
            else:
                m.commit()
            m.db.close()

    def _resume(self):
        if self._backup_timer is not None:
            self._backup_timer.cancel()
            self._backup_timer = None
            self.runtime.writable.set()

    def _backup_timeout(self):
        _LOGGER.warning("Kein Sicherungsende empfangen. ServerPulse setzt die Überwachung fort.")
        self._resume()

    async def _set_backup(self, active):
        # Run on the SQLite owner's loop, between synchronous write sections.
        if not active:
            self._resume()
        elif self._backup_timer is None:
            self.runtime.m.commit()
            self.runtime.writable.clear()
            self._backup_timer = self.loop.call_later(BACKUP_TIMEOUT, self._backup_timeout)

    async def set_backup(self, active):
        if not self.thread.is_alive():
            return
        await asyncio.shield(asyncio.wrap_future(self.started))
        await asyncio.wrap_future(
            asyncio.run_coroutine_threadsafe(self._set_backup(active), self.loop)
        )

    def tick(self):
        self.runtime.schedule(int(time.time()))
        self.snapshot()

    def snapshot(self):
        s = self.runtime.state()
        # Copy only what native entities need, never the editable configuration.
        snap = {
            t["id"]: {
                k: t[k]
                for k in (
                    "name",
                    "last",
                    "success",
                    "status",
                    "result",
                    "alarm",
                    "enabled",
                    "kind",
                    "warning",
                )
            }
            | {"https": t["url"].lower().startswith("https:")}
            for t in s["targets"]
        }
        snap["site"] = {
            "alarm": s["site"],
            "complete": s["complete"],
            "pending": len(s["pending"]),
        }
        if self.last_snapshot != snap:
            self.last_snapshot = copy.deepcopy(snap)
            self.owner.call_soon_threadsafe(self.publish, self.last_snapshot)

    async def push(self, receiver, title, message):
        if receiver not in self.receivers:
            raise RuntimeError("Empfänger fehlt")
        future = asyncio.run_coroutine_threadsafe(
            self.send(receiver, title, message), self.owner
        )
        try:
            async with asyncio.timeout(12):
                await asyncio.wrap_future(future)
        except Exception as exc:
            raise RuntimeError("Push fehlgeschlagen") from exc

    async def _command(self, action, data, receivers, zone):
        self.receivers = receivers
        self.zone = zone
        result = await self.runtime.action(action, data)
        if action not in ("history", "state", "push", "test"):
            self.snapshot()
        return copy.deepcopy(result)

    async def request(self, action, data, receivers, zone):
        if not self.thread.is_alive():
            raise RuntimeError("ServerPulse nicht bereit")
        return await asyncio.wrap_future(
            asyncio.run_coroutine_threadsafe(
                self._command(action, copy.deepcopy(data), receivers, zone), self.loop
            )
        )

    async def stop(self):
        if self.thread.is_alive() and not self.loop.is_closed():
            self.loop.call_soon_threadsafe(self.shutdown.set)
            await asyncio.to_thread(self.thread.join)
