"""Native Home Assistant lifecycle, admin commands and frontend."""

from pathlib import Path

import probatio as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import (
    EVENT_HOMEASSISTANT_STOP,
    EVENT_SERVICE_REGISTERED,
    EVENT_SERVICE_REMOVED,
    Platform,
)
from homeassistant.core import callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN, PANEL, VERSION
from .profile import receivers
from .worker import Worker

PLATFORMS = (Platform.SENSOR, Platform.BINARY_SENSOR)
ACTIONS = (
    "state",
    "history",
    "test",
    "save",
    "settings",
    "toggle",
    "delete",
    "maintenance",
    "push",
)


@websocket_api.websocket_command(
    {
        vol.Required("type"): DOMAIN + "/manage",
        vol.Required("action"): vol.In(ACTIONS),
        vol.Required("data"): dict,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def manage(hass, connection, msg):
    bridge = hass.data.get(DOMAIN, {}).get("bridge")
    if not bridge or bridge.stopped:
        connection.send_error(msg["id"], "not_ready", "ServerPulse nicht bereit.")
        return
    try:
        result = await bridge.worker.request(
            msg["action"], msg["data"], receivers(hass), hass.config.time_zone
        )
    except ValueError as exc:
        connection.send_error(
            msg["id"],
            "invalid_input",
            str(exc)
            if not str(exc).startswith("Invalid isoformat")
            else "Datum prüfen.",
        )
    except (TypeError, KeyError, OverflowError, RuntimeError):
        connection.send_error(
            msg["id"], "failed", "Aktion fehlgeschlagen. Eingabe und Verbindung prüfen."
        )
    else:
        connection.send_result(msg["id"], result)


class Bridge:
    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry
        self.listeners = set()
        self.snapshot = {}
        self.stopped = False
        self.worker = Worker(
            hass.config.path(".storage", f"{DOMAIN}.{entry.entry_id}.sqlite"),
            hass.config.config_dir,
            entry.data["receiver"],
            hass.config.time_zone,
            receivers(hass),
            self.push,
            self.publish,
        )

    async def push(self, receiver, title, message):
        if self.stopped or receiver not in receivers(self.hass):
            raise RuntimeError("Empfänger fehlt")
        await self.hass.services.async_call(
            "notify", receiver, {"title": title, "message": message}, blocking=True
        )

    @callback
    def publish(self, snapshot):
        if self.stopped:
            return
        before = self.snapshot
        self.snapshot = snapshot
        if (
            not before
            or before.keys() != snapshot.keys()
            or any(
                before[k].get("https") != v.get("https")
                or before[k].get("name") != v.get("name")
                for k, v in snapshot.items()
            )
        ):
            registry = er.async_get(self.hass)
            devices = dr.async_get(self.hass)
            for record in er.async_entries_for_config_entry(
                registry, self.entry.entry_id
            ):
                key, _, field = record.unique_id.partition("_")
                if key not in snapshot or (
                    field == "days" and not snapshot[key].get("https")
                ):
                    registry.async_remove(record.entity_id)
            for device in dr.async_entries_for_config_entry(
                devices, self.entry.entry_id
            ):
                for domain, key in device.identifiers:
                    if domain == DOMAIN and key not in snapshot:
                        devices.async_update_device(
                            device.id, remove_config_entry_id=self.entry.entry_id
                        )
                    elif (
                        domain == DOMAIN
                        and key != "site"
                        and device.name != snapshot[key]["name"]
                    ):
                        devices.async_update_device(
                            device.id, name=snapshot[key]["name"]
                        )
        for listener in tuple(self.listeners):
            listener()

    @callback
    def service_changed(self, event):
        if event.data.get("domain") == "notify" and not self.stopped:
            self.worker.loop.call_soon_threadsafe(
                setattr, self.worker, "receivers", receivers(self.hass)
            )

    async def stop(self, event=None):
        if not self.stopped:
            self.stopped = True
            await self.worker.stop()


async def setup(hass, entry):
    data = hass.data.setdefault(DOMAIN, {})
    folder = Path(__file__).parent / "frontend"
    if not data.get("registered"):
        await hass.http.async_register_static_paths(
            [
                StaticPathConfig(
                    "/serverpulse-panel.js", str(folder / "panel.js"), False
                ),
                StaticPathConfig(
                    "/serverpulse-card.js", str(folder / "card.js"), False
                ),
            ]
        )
        websocket_api.async_register_command(hass, manage)
        data["registered"] = True
    bridge = Bridge(hass, entry)
    entry.runtime_data = bridge
    data["bridge"] = bridge
    panel_ready = False
    try:
        await bridge.worker.start()
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL,
            webcomponent_name=PANEL + "-panel",
            sidebar_title="ServerPulse",
            sidebar_icon="mdi:server-network",
            require_admin=True,
            module_url=f"/serverpulse-panel.js?v={VERSION}",
        )
        panel_ready = True
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        entry.async_on_unload(
            hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, bridge.stop)
        )
        for event_type in (EVENT_SERVICE_REGISTERED, EVENT_SERVICE_REMOVED):
            entry.async_on_unload(
                hass.bus.async_listen(event_type, bridge.service_changed)
            )
    except BaseException as exc:
        if panel_ready:
            frontend.async_remove_panel(hass, PANEL)
        data.pop("bridge", None)
        await bridge.stop()
        if isinstance(exc, RuntimeError):
            raise ConfigEntryNotReady("ServerPulse nicht bereit") from exc
        raise
    return True


async def unload(hass, entry):
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await entry.runtime_data.stop()
    frontend.async_remove_panel(hass, PANEL)
    hass.data[DOMAIN].pop("bridge", None)
    return True
