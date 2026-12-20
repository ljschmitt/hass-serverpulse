from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from .entity import MonitorEntity, attach


async def async_setup_entry(hass, entry, async_add_entities):
    attach(entry, async_add_entities, MonitorSensor, False)


class MonitorSensor(MonitorEntity, SensorEntity):
    def __init__(self, bridge, key, field):
        super().__init__(bridge, key, field)
        if field in ("last", "success"):
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
        if field in ("days", "ms"):
            self._attr_native_unit_of_measurement = "d" if field == "days" else "ms"
            self._attr_device_class = SensorDeviceClass.DURATION

    @property
    def native_value(self):
        return self.value()
