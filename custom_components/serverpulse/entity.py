"""Stable identities for dynamically managed targets."""

from datetime import UTC, datetime

from homeassistant.core import callback
from homeassistant.helpers.entity import DeviceInfo, Entity

from .const import DOMAIN, TITLE

NAMES = {
    "status": "Status",
    "ms": "Response time",
    "last": "Last check",
    "success": "Last success",
    "days": "Certificate expiry",
    "problem": "Problem",
    "connection": "Connection problem",
    "pending": "Pending notifications",
}


def fields(key, t, binary):
    if key == "site":
        return ["connection" if binary else "pending"]
    if binary:
        return ["problem"]
    return ["status", "ms", "last", "success"] + (["days"] if t["https"] else [])


@callback
def attach(entry, add_entities, cls, binary):
    bridge = entry.runtime_data
    known = {}
    previous = {}

    @callback
    def update():
        nonlocal previous
        wanted = {
            (key, field)
            for key, t in bridge.snapshot.items()
            for field in fields(key, t, binary)
        }
        for pair in known.keys() - wanted:
            known.pop(pair)
        new = []
        for pair in sorted(wanted):
            if pair not in known:
                known[pair] = cls(bridge, *pair)
                new.append(known[pair])
            elif (
                previous.get(pair[0]) != bridge.snapshot[pair[0]]
                and known[pair].hass is not None
                and known[pair].entity_id
            ):
                known[pair].async_write_ha_state()
        previous = bridge.snapshot
        if new:
            add_entities(new)

    bridge.listeners.add(update)
    entry.async_on_unload(lambda: bridge.listeners.discard(update))
    update()


class MonitorEntity(Entity):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, bridge, key, field):
        self.bridge = bridge
        self.key = key
        self.field = field
        self._attr_unique_id = f"{key}_{field}"
        self._attr_name = NAMES[field]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, key)},
            name=bridge.snapshot[key].get("name", TITLE),
            manufacturer="SchmittIT",
            model="ServerPulse",
        )
        self._attr_entity_registry_enabled_default = True

    @property
    def row(self):
        return self.bridge.snapshot.get(self.key, {})

    @property
    def available(self):
        return bool(self.row) and not self.bridge.stopped

    @property
    def extra_state_attributes(self):
        if self.field == "connection":
            return {"references_ready": self.row.get("complete")}
        if self.field != "status":
            return None
        r = self.row.get("result", {})
        return {
            "monitor_target": self.key,
            "target_name": self.row.get("name"),
            "profile": self.row.get("kind"),
            "target_ip": r.get("ip"),
            "http_status": r.get("code"),
            "reason": r.get("error"),
            "response_ms": r.get("ms"),
            "last_check": self.row.get("last"),
            "incident_since": self.row.get("alarm"),
            "tls_warning": self.row.get("warning"),
        }

    def value(self):
        if self.field in ("last", "success"):
            ts = self.row.get(self.field)
            return datetime.fromtimestamp(ts, UTC) if ts else None
        if self.field in ("days", "ms"):
            return self.row.get("result", {}).get(self.field)
        return self.row.get(self.field)
