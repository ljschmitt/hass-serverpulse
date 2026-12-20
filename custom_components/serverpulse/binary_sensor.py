from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

from .entity import MonitorEntity, attach


async def async_setup_entry(hass, entry, async_add_entities):
    attach(entry, async_add_entities, MonitorProblem, True)


class MonitorProblem(MonitorEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def is_on(self):
        if self.row.get("alarm"):
            return True
        if self.key == "site":
            return False if self.row.get("complete") else None
        if self.row.get("status") in (
            "Pausiert",
            "Wartung",
            "Unbekannt",
            "Standort unklar",
        ):
            return None
        if self.row.get("kind") == "reference":
            return bool(self.row.get("result", {}).get("error"))
        return False
