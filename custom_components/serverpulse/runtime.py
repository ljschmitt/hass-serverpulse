import asyncio
import inspect
import logging
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import aiohttp

from .model import check, recipients
from .probe import probe

LOG = logging.getLogger("monitor")


class Runtime:
    def __init__(self, m, ha):
        self.m = m
        self.ha = ha
        self.running = {}
        self.health = {}
        self.writable = asyncio.Event()
        self.writable.set()

    async def measure(self, t, refs):
        r = await probe(t)
        now = int(time.time())
        if refs:
            await asyncio.gather(*refs, return_exceptions=True)
        # A backup can start while a probe is awaiting a network response.
        await self.writable.wait()
        if self.m.targets.get(t["id"]) is t:
            self.m.record(t, r, now)
            self.m.commit()

    def finished(self, task):
        if not task.cancelled() and task.exception():
            LOG.error("Messung nicht abgeschlossen")
            self.health["probe"] = "Fehler im Prüflauf"

    def schedule(self, now):
        m = self.m
        m.tick(now)
        self.running = {k: v for k, v in self.running.items() if not v.done()}
        refs = []
        for t in sorted(m.targets.values(), key=lambda x: x["kind"] != "reference"):
            key = t["id"]
            if not t["enabled"]:
                continue
            if key not in self.running and t["next"] <= now:
                t["next"] = now + t["interval"]
                task = asyncio.create_task(self.measure(t, tuple(refs)))
                self.running[key] = task
                task.add_done_callback(self.finished)
            if t["kind"] == "reference" and key in self.running:
                refs.append(self.running[key])

    async def dispatch(self):
        m = self.m
        now = int(time.time())
        for row in m.rows("SELECT * FROM queue WHERE due<=? ORDER BY seq", now):
            await self.writable.wait()
            t = m.targets.get(row["id"])
            # A window may have ended just before the scheduler's next tick.
            if t and (
                not t["enabled"] or t.get("check_after")
                or any(start <= time.time() for start, _ in t["maintenance"])
                or m.data["site"]
            ):
                continue
            if not m.rows("SELECT 1 FROM queue WHERE seq=?", row["seq"]):
                continue
            try:
                await self.ha.push(row["receiver"], row["title"], row["message"])
            except (aiohttp.ClientError, TimeoutError, RuntimeError, ValueError):
                await self.writable.wait()
                delay = min(3600, 15 * 2 ** min(8, row["tries"]))
                m.db.execute(
                    "UPDATE queue SET tries=tries+1,due=? WHERE seq=?",
                    (now + delay, row["seq"]),
                )
            else:
                await self.writable.wait()
                m.db.execute("DELETE FROM queue WHERE seq=?", (row["seq"],))
            m.commit()

    def cleanup(self):
        self.m.prune(time.time())
        self.m.commit()

    async def loop(self, name, func, delay):
        while True:
            try:
                await self.writable.wait()
                if inspect.iscoroutinefunction(func):
                    await func()
                else:
                    func()
                self.health.pop(name, None)
            except Exception:  # noqa: BLE001 - isolate workers, omit potentially sensitive exception text
                self.health[name] = f"{name} nicht bereit"
                LOG.warning("%s nicht bereit", name)
                if name == "Home Assistant":
                    self.ha.ready = False
                await asyncio.sleep(5)
            await asyncio.sleep(delay)

    def state(self):
        m = self.m
        now = int(time.time())
        return {
            "targets": [dict(t, status=m.status(t, now)) for t in m.targets.values()],
            "settings": m.settings,
            "receivers": self.ha.receivers,
            "zone": self.ha.zone,
            "site": m.data["site"],
            "complete": len(m.refs()) == 2
            and all(
                not m.stale(t, now) and not m.maintenance(t, now) for t in m.refs()
            ),
            "pending": m.rows(
                "SELECT receiver,title,tries,due FROM queue ORDER BY seq"
            ),
            "health": list(self.health.values()),
            "ready": self.ha.ready,
            "now": now,
        }

    async def action(self, action, d):
        check(isinstance(d, dict), "Eingabedaten fehlen.")
        if not self.writable.is_set() and action not in ("state", "history"):
            raise ValueError("HA-Sicherung läuft. Bitte nach der Sicherung erneut versuchen.")
        m = self.m
        key = d.get("id")
        if action == "state":
            state = self.state()
            state["backup_active"] = not self.writable.is_set()
            if state["backup_active"]:
                state["health"].append(
                    "HA-Sicherung läuft. Prüfungen, Meldungen und Änderungen pausieren vorübergehend."
                )
            state["storage"] = m.storage.info() | m.storage.forecast(m.targets.values())
            if state["storage"]["used_bytes"] >= state["storage"]["limit_bytes"] * 0.95:
                state["health"].append(
                    "Speicherreserve erreicht. Älteste Messwerte entfallen. Bei Platzmangel wird der Verlauf ausgesetzt."
                )
            return state
        if action == "history":
            return m.history(key)
        if action in ("delete", "maintenance", "test", "toggle"):
            check(key in m.targets, "Ziel nicht gefunden.")
            t = m.targets[key]
        if action in ("save", "settings", "push"):
            selected = recipients(d.get("receiver"))
            check(
                all(device in self.ha.receivers for device in selected),
                "Push-Ziel ist nicht eingerichtet.",
            )
        if action == "save":
            key = m.save(d)
            # A save replaces the target object. An in-flight probe for the
            # previous object will be discarded, so don't wait a full interval.
            target = m.targets[key]
            task = self.running.get(key)
            if target["enabled"] and not target["last"] and task and not task.done():
                target["next"] = 0
        elif action == "toggle":
            m.save(dict(t, enabled=not t["enabled"]))
        elif action == "settings":
            m.update_settings(d)
        elif action == "delete":
            m.delete(key)
        elif action == "maintenance":

            def epoch(value):
                return int(
                    datetime.fromisoformat(value)
                    .replace(tzinfo=ZoneInfo(self.ha.zone))
                    .timestamp()
                )

            m.schedule(key, d.get("group"), epoch(d["start"]), epoch(d["end"]))
        elif action == "test":
            check(t["enabled"], "Ziel vor einem Test ausdrücklich aktivieren.")
            check(
                key not in self.running or self.running[key].done(),
                "Prüfung läuft bereits.",
            )
            self.running[key] = asyncio.create_task(probe(t))
            return await self.running[key]
        elif action == "push":
            check(selected, "Empfänger auswählen.")
            results = await asyncio.gather(
                *(
                    self.ha.push(
                        device,
                        "Test · ServerPulse",
                        "Dies ist eine Testnachricht. Keine Störung.",
                    )
                    for device in selected
                ),
                return_exceptions=True,
            )
            failed = [
                device
                for device, result in zip(selected, results, strict=True)
                if isinstance(result, BaseException)
            ]
            return {"failed": failed}
        else:
            raise ValueError("Unbekannte Aktion.")
        m.commit()
        return {"id": key}
