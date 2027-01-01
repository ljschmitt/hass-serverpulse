"""Bound the ServerPulse SQLite file independently of HA's recorder."""

import sqlite3

MB = 1_000_000
DEFAULT_LIMIT_MB = 160


class Storage:
    def __init__(self, db):
        self.db = db
        self.page_size = self._pragma("page_size")

    def _pragma(self, option):
        return self.db.execute("PRAGMA " + option).fetchone()[0]

    def _used(self):
        return self._pragma("page_count") - self._pragma("freelist_count")

    def _apply(self, mb):
        pages = mb * MB // self.page_size
        if self._pragma(f"max_page_count={pages}") != pages:
            raise ValueError("Die Datenbank passt nicht in das gewählte Limit.")
        self.limit_mb = mb
        # Leave space for incidents, pending messages and configuration writes.
        self.threshold = pages * 95 // 100

    def start(self, saved):
        # Never discard history just because a pre-limit database was upgraded.
        size = self._pragma("page_count") * self.page_size
        if saved is None:
            saved = max(DEFAULT_LIMIT_MB, (size * 11 + 10 * MB - 1) // (10 * MB))
        self._apply(max(saved, (size + MB - 1) // MB))
        return self.limit_mb

    def info(self):
        return {
            "page_bytes": self.page_size,
            "file_bytes": self._pragma("page_count") * self.page_size,
            "used_bytes": self._used() * self.page_size,
            "limit_bytes": self._pragma("max_page_count") * self.page_size,
        }

    def forecast(self, targets):
        """Estimate coverage at the configured polling rate, including the index."""
        daily = sum(86400 / t["interval"] for t in targets if t["enabled"])
        # Conservative estimate per row. IP lengths, errors and incidents vary.
        capacity = self.threshold * self.page_size / 140
        oldest = self.db.execute("SELECT MIN(ts) FROM samples").fetchone()[0]
        return {
            "oldest": oldest,
            "capacity_days": round(capacity / daily, 1) if daily else None,
        }

    def make_room(self, threshold=None):
        """Recycle oldest samples only. Keep incidents, settings and push queue."""
        if threshold is None:
            threshold = self.threshold
        if self._used() < threshold:
            return True
        # Free a small batch to avoid sorting again on every measurement.
        target = threshold - max(1, threshold // 50)
        while (used := self._used()) > target:
            # Scale the batch for large, explicitly requested reductions.
            batch = max(4096, (used - target) * self.page_size // 200)
            deleted = self.db.execute(
                """DELETE FROM samples WHERE rowid IN
                   (SELECT rowid FROM samples ORDER BY ts, rowid LIMIT ?)""",
                (batch,),
            ).rowcount
            if not deleted:
                return self._used() < threshold
        return True

    def resize(self, mb, confirmed):
        if type(mb) is not int or not 8 <= mb <= 4096:
            raise ValueError("Das Speicherlimit muss zwischen 8 und 4096 MB liegen.")
        if mb == self.limit_mb:
            return
        pages = mb * MB // self.page_size
        threshold = pages * 95 // 100
        if self._pragma("page_count") < threshold:
            self._apply(mb)
            return
        if not confirmed:
            raise ValueError(
                "Verkleinerung bitte bestätigen. Älteste Messwerte können entfallen."
            )
        # Only an explicit reduction below the existing size needs compaction.
        # Incremental vacuum allows deletion and shrinking in one transaction.
        self.db.commit()
        try:
            if self._pragma("auto_vacuum") != 2:
                self.db.execute("PRAGMA auto_vacuum=INCREMENTAL")
                self.db.execute("VACUUM")
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                if not self.make_room(threshold):
                    raise ValueError(
                        "Zu wenig Platz für Vorfälle und Einstellungen. Bitte ein größeres Limit wählen."
                    )
                self.db.execute("PRAGMA incremental_vacuum").fetchall()
                if self._pragma("page_count") > pages:
                    raise ValueError("Die Datenbank passt nicht in das gewählte Limit.")
        except sqlite3.Error as exc:
            raise ValueError(
                "Verkleinerung fehlgeschlagen. Freien Speicher prüfen."
            ) from exc
        self._apply(mb)
