"""Exercise the native boundary offline using small HA stand-ins."""

import asyncio
import importlib
import json
import sys
import types
from unittest.mock import AsyncMock, MagicMock

import pytest
from conftest import PHONE, SEEDS
from test_monitor import OK

from custom_components.serverpulse import runtime
from custom_components.serverpulse.const import DOMAIN, PROFILE
from custom_components.serverpulse.worker import Worker


async def test_worker(tmp_path, monkeypatch):
    (tmp_path / PROFILE).write_text(json.dumps({"targets": SEEDS, "receiver": PHONE}))
    db = tmp_path / "local.sqlite"
    snapshots = []
    send = AsyncMock()
    fake = AsyncMock(return_value=OK)
    monkeypatch.setattr(runtime, "probe", fake)
    worker = Worker(
        db, tmp_path, PHONE, "Europe/Berlin", [PHONE], send, snapshots.append
    )
    await worker.start()

    async def request(action, **payload):
        return await worker.request(action, payload, [PHONE], "Europe/Berlin")

    try:
        state = await request("state")
        assert len(state["targets"]) == 8 and not fake.called
        key = state["targets"][0]["id"]
        assert snapshots[0][key]["status"] == "Pausiert"
        with pytest.raises(ValueError):
            await request("test", id=key)
        with pytest.raises(ValueError):
            await request("push", receiver="other")
        assert not send.called
        await request("push", receiver=PHONE)
        assert send.await_count == 1
        await request("toggle", id=key)
        await request("test", id=key)
        assert not (await request("history", id=key))["samples"]
        async with asyncio.timeout(4):
            while snapshots[-1][key]["status"] != "Verfügbar":
                await asyncio.sleep(0.05)
        assert len((await request("history", id=key))["samples"]) == 1
        await request("delete", id=key)
        assert key not in snapshots[-1]
    finally:
        await worker.stop()
    assert not worker.thread.is_alive()
    again = Worker(db, tmp_path, "", "Europe/Berlin", [], send, snapshots.append)
    await again.start()
    try:
        state = await again.request("state", {}, [], "Europe/Berlin")
        assert len(state["targets"]) == 7 and state["settings"]["receiver"] == [PHONE]
    finally:
        await again.stop()


@pytest.fixture
def native(monkeypatch):
    class Base:
        hass = None
        entity_id = None

        def async_write_ha_state(self):
            pass

    class Sensor(Base):
        pass

    class Binary(Base):
        pass

    class Flow:
        def __init_subclass__(cls, domain):
            assert domain == DOMAIN

        def _async_current_entries(self):
            return []

        def async_create_entry(self, **kwargs):
            return kwargs

        def async_show_form(self, **kwargs):
            return kwargs

    def module(name, **attrs):
        obj = types.ModuleType(name)
        obj.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, name, obj)
        return obj

    module("homeassistant", config_entries=types.SimpleNamespace(ConfigFlow=Flow))
    module("homeassistant.core", callback=lambda fn: fn)
    module("homeassistant.helpers.entity", Entity=Base, DeviceInfo=dict)
    module(
        "homeassistant.components.sensor",
        SensorEntity=Sensor,
        SensorDeviceClass=types.SimpleNamespace(
            TIMESTAMP="timestamp", DURATION="duration"
        ),
    )
    module(
        "homeassistant.components.binary_sensor",
        BinarySensorEntity=Binary,
        BinarySensorDeviceClass=types.SimpleNamespace(PROBLEM="problem"),
    )
    devices = MagicMock()
    entities = MagicMock()
    devices.async_entries_for_config_entry.return_value = []
    entities.async_entries_for_config_entry.return_value = []
    module(
        "homeassistant.helpers",
        device_registry=devices,
        entity_registry=entities,
        config_validation=types.SimpleNamespace(multi_select=lambda options: list),
    )
    module(
        "homeassistant.const",
        Platform=types.SimpleNamespace(SENSOR="sensor", BINARY_SENSOR="binary_sensor"),
        EVENT_HOMEASSISTANT_STOP="stop",
        EVENT_SERVICE_REGISTERED="registered",
        EVENT_SERVICE_REMOVED="removed",
    )

    def admin(fn):
        async def wrapper(hass, c, msg):
            if not c.user.is_admin:
                raise PermissionError
            return await fn(hass, c, msg)

        return wrapper

    ws = types.SimpleNamespace(
        websocket_command=lambda schema: lambda f: f,
        require_admin=admin,
        async_response=lambda f: f,
        async_register_command=MagicMock(),
    )
    module(
        "homeassistant.components",
        frontend=MagicMock(),
        panel_custom=types.SimpleNamespace(async_register_panel=AsyncMock()),
        websocket_api=ws,
    )
    module("homeassistant.components.http", StaticPathConfig=lambda *args: args)
    module("homeassistant.exceptions", ConfigEntryNotReady=RuntimeError)
    modules = [
        importlib.import_module("custom_components.serverpulse." + n)
        for n in ("sensor", "binary_sensor", "config_flow", "integration")
    ]
    yield modules
    for mod in [
        *modules,
        importlib.import_module("custom_components.serverpulse.entity"),
    ]:
        sys.modules.pop(mod.__name__, None)


async def test_lifecycle_and_entities(native, tmp_path):
    sensor, binary, flow, api = native
    (tmp_path / PROFILE).write_text(json.dumps({"targets": SEEDS, "receiver": PHONE}))
    hass = MagicMock()
    hass.data = {}
    hass.config.config_dir = str(tmp_path)
    hass.config.path = lambda *args: str(tmp_path.joinpath(*args))
    hass.config.time_zone = "Europe/Berlin"
    hass.async_add_executor_job = asyncio.to_thread
    hass.services.async_services.return_value = {"notify": {PHONE: {}}}
    hass.http.async_register_static_paths = AsyncMock()
    hass.config_entries.async_forward_entry_setups = AsyncMock()
    hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)
    config = flow.ServerPulseFlow()
    config.hass = hass
    form = await config.async_step_user()
    assert form["data_schema"]({}) == {"receiver": [PHONE]}
    result = await config.async_step_user({"receiver": [PHONE]})
    assert result["title"] == "ServerPulse"
    entry = MagicMock()
    entry.entry_id = "lab"
    entry.data = result["data"]
    await api.setup(hass, entry)
    bridge = entry.runtime_data
    added = []
    try:
        await sensor.async_setup_entry(hass, entry, added.extend)
        await binary.async_setup_entry(hass, entry, added.extend)
        assert len(added) == 50
        assert len({e._attr_unique_id for e in added}) == 50
        assert api.panel_custom.async_register_panel.call_args.kwargs["require_admin"]
        panel = api.panel_custom.async_register_panel.call_args.kwargs
        assert panel["sidebar_title"] == "ServerPulse"
        assert panel["frontend_url_path"] == "serverpulse"
        assert panel["webcomponent_name"] == "serverpulse-panel"
        conn = MagicMock()
        conn.user.is_admin = False
        msg = {"action": "state", "id": 1, "data": {}}
        with pytest.raises(PermissionError):
            await api.manage(hass, conn, msg)
        conn.user.is_admin = True
        await api.manage(hass, conn, msg)
        state = conn.send_result.call_args.args[1]
        first = state["targets"][0]
        uid = first["id"] + "_status"
        entity = next(x for x in added if x._attr_unique_id == uid)
        assert entity.native_value == "Pausiert"
        await api.manage(
            hass, conn, dict(msg, action="save", data=dict(first, name="Renamed"))
        )
        assert (
            entity.extra_state_attributes["target_name"] == "Renamed"
            and len(added) == 50
        )
        await api.manage(
            hass,
            conn,
            dict(msg, action="save", data=dict(first, id=None, name="Additional")),
        )
        assert len(added) == 56
        api.dr.async_entries_for_config_entry.return_value = [
            types.SimpleNamespace(id="old", identifiers={(DOMAIN, first["id"])}),
            types.SimpleNamespace(id="site", identifiers={(DOMAIN, "site")}),
            types.SimpleNamespace(id="other", identifiers={("other", first["id"])}),
        ]
        await api.manage(
            hass, conn, dict(msg, action="delete", data={"id": first["id"]})
        )
        api.dr.async_get.return_value.async_remove_device.assert_called_once_with("old")
        api.dr.async_entries_for_config_entry.return_value = []
        assert not entity.available
    finally:
        assert await api.unload(hass, entry)
    assert not bridge.worker.thread.is_alive()
    await api.setup(hass, entry)
    assert hass.http.async_register_static_paths.await_count == 1
    assert await api.unload(hass, entry)
