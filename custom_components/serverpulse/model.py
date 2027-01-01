import json
import re
import sqlite3
import time
import uuid
from urllib.parse import urlsplit

from .probe import parse
from .storage import Storage

DEFAULTS = {
    "remind": 24,
    "warn": 14,
    "urgent": 3,
    "retention": 30,
    "incidents": 90,
    "confirm": 2,
    "stale": 3,
    "receiver": [],
}
REFERENCES = [
    ("Cloudflare", "reference", "https://www.cloudflare.com/", ""),
    ("Google", "reference", "https://www.google.com/generate_204", ""),
]


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def number(d, k, low, high):
    check(
        type(d.get(k)) is int and low <= d[k] <= high,
        f"{k} muss zwischen {low} und {high} liegen.",
    )


def string(v, limit):
    check(
        isinstance(v, str) and len(v) <= limit and not any(ord(c) < 32 for c in v),
        "Text ungültig oder zu lang.",
    )
    return v.strip()


def recipients(value):
    """Accept the original single receiver and keep each selected device once."""
    if isinstance(value, str):
        value = [value] if value else []
    check(
        isinstance(value, list)
        and all(
            isinstance(device, str)
            and len(device) <= 120
            and re.fullmatch(r"mobile_app_[a-z0-9_]+", device)
            for device in value
        ),
        "Ungültiges Push-Ziel.",
    )
    return list(dict.fromkeys(value))


def validate(d):
    t = {
        k: d.get(k)
        for k in (
            "name",
            "kind",
            "url",
            "marker",
            "group",
            "code",
            "interval",
            "timeout",
            "receiver",
            "enabled",
        )
    }
    for k, n in (("name", 64), ("group", 48), ("marker", 150)):
        t[k] = string(t[k], n)
    check(
        t["name"] and t["kind"] in ("web", "panel", "nextcloud", "reference"),
        "Name und Prüfprofil angeben.",
    )
    parse(t["url"], t["kind"] != "web")
    number(t, "interval", 10, 86400)
    number(t, "timeout", 1, min(60, t["interval"] - 1))
    number(t, "code", 200, 599)
    check(not 300 <= t["code"] < 400, "Weiterleitungen werden nicht verfolgt.")
    check(
        t["kind"] not in ("panel", "nextcloud") or t["code"] == 200,
        "HTTP 200 erforderlich.",
    )
    check(t["kind"] != "panel" or t["marker"], "Textmerkmal der Anmeldeseite fehlt.")
    check(type(t["enabled"]) is bool, "Aktivierung fehlt.")
    t["receiver"] = recipients(t["receiver"])
    return t


def duration(seconds):
    m, s = divmod(max(0, int(seconds)), 60)
    h, m = divmod(m, 60)
    return f"{h} Std. {m} Min. {s} Sek."


def fresh():
    return {
        "last": None,
        "success": None,
        "fail": 0,
        "first": None,
        "alarm": None,
        "warning": 0,
        "maintenance": [],
        "gap": False,
        "result": {},
        "next": 0,
        "hold": False,
        "reminded": 0,
    }


class Monitor:
    def __init__(self, path, seeds=(), receiver=""):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        # Keep rollback protection, but never unlink the journal at commit
        # while a backup tool may be enumerating the configuration directory.
        self.db.execute("PRAGMA journal_mode=TRUNCATE").fetchone()
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS state(data TEXT);
        CREATE TABLE IF NOT EXISTS samples(id TEXT, ts INTEGER, category TEXT, ms INTEGER, code INTEGER,
          ip TEXT, days INTEGER,error TEXT);
        CREATE INDEX IF NOT EXISTS times ON samples(id,ts);
        CREATE TABLE IF NOT EXISTS incidents(id TEXT, start INTEGER, end INTEGER, reason TEXT, gap INTEGER);
        """)
        # A retry belongs to exactly one device. Preserve existing pending messages.
        if self.db.execute("PRAGMA user_version").fetchone()[0] == 0:
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                self.db.execute("""CREATE TABLE deliveries(
                    seq INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT, topic TEXT,
                    receiver TEXT, title TEXT, message TEXT, tries INTEGER,
                    due INTEGER, UNIQUE(id,topic,receiver))""")
                if self.db.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='queue'"
                ).fetchone():
                    self.db.execute("""INSERT INTO deliveries
                        SELECT rowid,id,topic,receiver,title,message,tries,due FROM queue""")
                    self.db.execute("DROP TABLE queue")
                self.db.execute("ALTER TABLE deliveries RENAME TO queue")
                self.db.execute("PRAGMA user_version=1")
        row = self.db.execute("SELECT data FROM state").fetchone()
        if row:
            self.data = json.loads(row[0])
            for item in (self.settings, *self.targets.values()):
                item["receiver"] = recipients(item["receiver"])
        else:
            self.data = {
                "targets": {},
                "settings": DEFAULTS.copy(),
                "site": None,
                "rounds": 0,
                "stamp": 0,
            }
            self.settings["receiver"] = recipients(receiver)
            for name, kind, url, marker in [*seeds, *REFERENCES]:
                self.save(
                    {
                        "name": name,
                        "kind": kind,
                        "url": url,
                        "marker": marker,
                        "code": 204 if name == "Google" else 200,
                        "group": "",
                        "interval": 60,
                        "timeout": 10,
                        "receiver": receiver,
                        "enabled": False,
                    }
                )
            self.commit()
        self.storage = Storage(self.db)
        self.settings["limit_mb"] = self.storage.start(self.settings.get("limit_mb"))

    @property
    def targets(self):
        return self.data["targets"]

    @property
    def settings(self):
        return self.data["settings"]

    def commit(self):
        self.db.execute("DELETE FROM state")
        self.db.execute("INSERT INTO state VALUES (?)", (json.dumps(self.data),))
        self.db.commit()

    def remove_unselected(self, key, old, selected):
        self.db.executemany(
            "DELETE FROM queue WHERE id=? AND receiver=?",
            ((key, device) for device in set(old) - set(selected)),
        )

    def update_settings(self, d):
        for k, lo, hi in (
            ("remind", 0, 8760),
            ("warn", 2, 365),
            ("urgent", 1, 364),
            ("retention", 1, 365),
            ("incidents", 1, 3650),
            ("confirm", 2, 10),
            ("stale", 2, 20),
        ):
            number(d, k, lo, hi)
        check(d["urgent"] < d["warn"], "Die dringende Warnung muss später liegen.")
        selected = recipients(d.get("receiver"))
        self.storage.resize(
            d.get("limit_mb", self.settings["limit_mb"]), d.get("confirm_trim") is True
        )
        self.settings["limit_mb"] = self.storage.limit_mb
        self.remove_unselected("site", self.settings["receiver"], selected)
        self.settings.update({k: d[k] for k in DEFAULTS if k != "receiver"})
        self.settings["receiver"] = selected
        if d.get("apply_all") is True:
            for t in self.targets.values():
                if t["kind"] != "reference":
                    self.remove_unselected(t["id"], t["receiver"], selected)
                    t["receiver"] = selected.copy()

    def save(self, d):
        cfg = validate(d)
        key = d.get("id") or uuid.uuid4().hex
        old = self.targets.get(key)
        check(not d.get("id") or old, "Ziel nicht gefunden.")
        if cfg["kind"] == "reference" and cfg["enabled"]:
            refs = [x for x in self.refs() if x["id"] != key]
            check(len(refs) < 2, "Maximal zwei aktive Referenzen auswählen.")
            check(
                all(
                    urlsplit(x["url"]).hostname != urlsplit(cfg["url"]).hostname
                    for x in refs
                ),
                "Getrennte Referenzhosts wählen.",
            )
        t = old.copy() if old else fresh()
        if old and (old["url"], old["kind"]) != (cfg["url"], cfg["kind"]):
            check(
                not old["alarm"],
                "Offenen Vorfall zuerst klären oder neues Ziel anlegen.",
            )
            # Keep HA identity and maintenance. Old samples stay in their series.
            t = dict(fresh(), maintenance=old["maintenance"],
                     series=old.get("series", 0) + 1, changed_at=int(time.time()))
            self.db.execute("DELETE FROM queue WHERE id=?", (key,))
        if old and not cfg["enabled"]:
            self.db.execute("DELETE FROM queue WHERE id=?", (key,))
        elif old:
            self.remove_unselected(key, old["receiver"], cfg["receiver"])
        if old and old["enabled"] != cfg["enabled"]:
            if old["enabled"]:
                t["paused_at"] = int(time.time())
            elif t.get("paused_at"):
                self.sample(t, t.pop("paused_at"), "Pause", {})
            t.update(
                last=None,
                fail=0,
                first=None,
                next=0,
                hold=False,
                result={},
                gap=bool(t["alarm"]),
            )
        t.update(cfg, id=key)
        self.targets[key] = t
        return key

    def delete(self, key):
        del self.targets[key]
        self.db.execute("DELETE FROM samples WHERE id GLOB ?", (key + ":*",))
        for table in ("samples", "incidents", "queue"):
            self.db.execute(f"DELETE FROM {table} WHERE id=?", (key,))

    def refs(self):
        return [
            t
            for t in self.targets.values()
            if t["enabled"] and t["kind"] == "reference"
        ]

    def stale(self, t, now):
        return (
            not t["last"] or now - t["last"] >= t["interval"] * self.settings["stale"]
        )

    def status(self, t, now):
        if not t["enabled"]:
            return "Pausiert"
        if self.maintenance(t, now):
            return "Wartung"
        if self.stale(t, now):
            return "Unbekannt"
        if t["hold"]:
            return "Standort unklar"
        if t["alarm"]:
            return "Störung"
        if t["fail"]:
            return "Verdacht"
        return "Verfügbar"

    def maintenance(self, t, now):
        return any(a <= now < b for a, b in t["maintenance"])

    def schedule(self, key, group, start, end):
        check(
            type(start) is int
            and type(end) is int
            and start < end
            and end > time.time(),
            "Gültigen Zeitraum mit Ende in der Zukunft wählen.",
        )
        target = self.targets[key]
        check(not group or target["group"], "Keine Gruppe zugewiesen.")
        for t in self.targets.values():
            if t == target or (group and t["group"] == target["group"]):
                t["maintenance"].append([start, end])
                t["maintenance"].sort()

    def tick(self, now):
        self.location(now)
        for t in self.targets.values():
            if not t["enabled"]:
                continue
            if any(end <= now for _, end in t["maintenance"]):
                t["check_after"] = max(end for _, end in t["maintenance"] if end <= now)
                t["maintenance"] = [w for w in t["maintenance"] if w[1] > now]
                t.update(next=0, fail=0, first=None)
            if t["last"] and t["next"] and now >= t["next"] + t["interval"]:
                self.sample(t, t["next"], "Lücke", {})
                t.update(gap=True, fail=0, first=None, next=0)

    @staticmethod
    def series_id(t):
        return f"{t['id']}:{t['series']}" if t.get("series") else t["id"]

    def sample(self, t, ts, category, r):
        if not self.storage.make_room():
            return
        self.db.execute(
            "INSERT INTO samples VALUES(?,?,?,?,?,?,?,?)",
            (
                self.series_id(t),
                ts,
                category,
                r.get("ms"),
                r.get("code"),
                r.get("ip"),
                r.get("days"),
                r.get("error", ""),
            ),
        )

    def notify(self, t, title, msg, topic="incident"):
        key = t["id"] if t else "site"
        selected = t["receiver"] if t else self.settings["receiver"]
        for receiver in selected:
            self.db.execute(
                """INSERT OR REPLACE INTO queue
                (id,topic,receiver,title,message,tries,due) VALUES(?,?,?,?,?,0,0)""",
                (key, topic, receiver, title, msg),
            )

    def incident(self, key, start, reason):
        self.db.execute(
            "INSERT INTO incidents VALUES(?,?,NULL,?,0)", (key, start, reason)
        )

    def close(self, key, ts, gap):
        self.db.execute(
            "UPDATE incidents SET end=?,gap=? WHERE id=? AND end IS NULL",
            (ts, gap, key),
        )

    def location(self, now):
        refs = self.refs()
        complete = len(refs) == 2 and all(
            not self.stale(t, now) and not self.maintenance(t, now) for t in refs
        )
        recovered = any(
            not self.stale(t, now) and not t["result"]["error"] for t in refs
        )
        if (self.data["site"] or self.data["rounds"]) and (recovered or len(refs) < 2):
            if self.data["site"]:
                self.close("site", now, True)
                self.notify(
                    None,
                    "Standortprüfung",
                    "Referenz wieder erreichbar. Dienste werden neu geprüft."
                    if recovered
                    else "Standortprüfung eingeschränkt.",
                )
            self.data.update(site=None, rounds=0, stamp=0, ref_times={})
            for t in self.targets.values():
                if t["hold"]:
                    t.update(hold=False, fail=0, first=None, next=0)
        if not complete or recovered:
            self.data["rounds"] = 0
            self.data["ref_times"] = {}
            return
        # A new round needs a new measurement from BOTH reference providers.
        previous = self.data.get("ref_times", {})
        if all(t["last"] > previous.get(t["id"], 0) for t in refs):
            self.data.update(
                ref_times={t["id"]: t["last"] for t in refs},
                stamp=max(t["last"] for t in refs),
                rounds=self.data["rounds"] + 1,
            )

    def record(self, t, r, now):
        if now < t.get("check_after", 0):
            # A completed probe can still be waiting for references or a backup.
            self.sample(t, now, "Wartung", r)
            return
        prev = t["last"]
        t.update(last=now, result=r)
        if prev and now - prev > t["interval"] * 1.5 and not t["gap"]:
            self.sample(t, prev + t["interval"], "Lücke", {})
            t.update(gap=True, fail=0, first=None)
        if self.maintenance(t, now):
            self.sample(t, now, "Wartung", r)
            return
        t.pop("check_after", None)
        error = r["error"]
        if not error:
            t["success"] = now
        if t["kind"] == "reference":
            t["fail"] = t["fail"] + 1 if error else 0
            self.sample(t, now, "Fehler" if error else "Erfolg", r)
            self.location(now)
            return
        if self.data["site"] or (error and self.data["rounds"]):
            was_held = t["hold"]
            t.update(hold=True, gap=True)
            self.sample(t, now, "Standort", r)
            if (
                not self.data["site"]
                and self.data["rounds"] >= 2
                and was_held
                and t.get("suspect_round") != self.data["stamp"]
            ):
                self.data["site"] = t.get("suspect_since", now)
                self.incident(
                    "site", self.data["site"], "Verbindung am Messstandort unklar"
                )
                self.notify(
                    None,
                    "Verbindung am Messstandort unklar",
                    "Beide Referenzen und mindestens ein Dienst sind ausgefallen. Internetzugang prüfen.",
                )
            t.update(
                suspect_round=self.data["stamp"],
                suspect_since=t.get("suspect_since", now) if was_held else now,
            )
            return
        t["hold"] = False
        self.sample(t, now, "Fehler" if error else "Erfolg", r)
        days = r.get("days")
        if days is not None:
            warn = (
                2
                if days < self.settings["urgent"]
                else 1
                if days < self.settings["warn"]
                else 0
            )
            if warn > t["warning"] or (not warn and t["warning"]):
                self.notify(
                    t,
                    ("Zertifikatswarnung" if warn else "Zertifikat erneuert")
                    + " · "
                    + t["name"],
                    f"Restlaufzeit {days} Tage",
                    "tls",
                )
            t["warning"] = warn
        if error:
            if not t["fail"]:
                t["first"] = now
            t["fail"] += 1
            if not t["alarm"] and t["fail"] >= self.settings["confirm"]:
                t.update(alarm=t["first"], reminded=now, gap=False)
                self.incident(t["id"], t["alarm"], error)
                self.notify(
                    t,
                    "Störung · " + t["name"],
                    f"{error} · seit {duration(now - t['alarm'])}",
                )
            elif t["alarm"]:
                self.db.execute(
                    "UPDATE incidents SET reason=? WHERE id=? AND end IS NULL",
                    (error, t["id"]),
                )
                hours = self.settings["remind"]
                if hours and now - t["reminded"] >= hours * 3600:
                    t["reminded"] = now
                    self.notify(t, "Erinnerung · " + t["name"], error)
        else:
            if t["alarm"]:
                self.close(t["id"], now, t["gap"])
                self.notify(
                    t,
                    "Entwarnung · " + t["name"],
                    "Ausfalldauer "
                    + ("etwa " if t["gap"] else "")
                    + duration(now - t["alarm"])
                    + f" · {r['ms']} ms",
                )
            t.update(fail=0, first=None, alarm=None, gap=False)

    def prune(self, now):
        self.db.execute(
            "DELETE FROM samples WHERE ts<?",
            (now - self.settings["retention"] * 86400,),
        )
        self.db.execute(
            "DELETE FROM incidents WHERE end<?",
            (now - self.settings["incidents"] * 86400,),
        )

    def rows(self, sql, *args):
        return [dict(row) for row in self.db.execute(sql, args)]

    def history(self, key):
        check(key in self.targets, "Ziel nicht gefunden.")
        series = self.series_id(self.targets[key])
        counts = {
            r["category"]: r["n"]
            for r in self.rows(
                "SELECT category,count(*) n FROM samples WHERE id=? GROUP BY category",
                series,
            )
        }
        ok = counts.get("Erfolg", 0)
        total = ok + counts.get("Fehler", 0)
        return {
            "counts": counts,
            "availability": round(100 * ok / total, 2) if total else None,
            "samples": self.rows(
                "SELECT *, id != ? AS previous FROM samples "
                "WHERE id=? OR id GLOB ? ORDER BY ts DESC, rowid DESC LIMIT 100",
                series, key, key + ":*",
            ),
            "incidents": self.rows(
                "SELECT * FROM incidents WHERE id=? ORDER BY start DESC LIMIT 50", key
            ),
        }
