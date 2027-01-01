"""Isolated API check, with no configured HA instance and no active targets."""

import importlib.util
import sys
import types

if not importlib.util.find_spec("hass_nabucasa"):
    m = types.ModuleType("hass_nabucasa")
    m.remote = types.SimpleNamespace()
    sys.modules["hass_nabucasa"] = m
if not importlib.util.find_spec("habluetooth"):
    m = types.ModuleType("habluetooth")
    m.BluetoothServiceInfoBleak = object
    sys.modules["habluetooth"] = m


import asyncio
import json
import tempfile
import types
from pathlib import Path
from unittest.mock import MagicMock

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import Unauthorized

from custom_components.serverpulse import (
    backup,
    binary_sensor,
    config_flow,
    integration,
    sensor,
)
from custom_components.serverpulse.const import DOMAIN
from custom_components.serverpulse.model import Monitor
from custom_components.serverpulse.profile import load_profile


async def run():
    with tempfile.TemporaryDirectory() as td:
        hass = HomeAssistant(td)
        flow = config_flow.ServerPulseFlow()
        flow.hass = hass
        hass.config_entries = MagicMock()
        hass.config_entries.async_entries.return_value = []
        form = await flow.async_step_user()
        assert form["data_schema"]({}) == {"receiver": []}
        assert integration.manage._ws_schema(
            {"type": DOMAIN + "/manage", "action": "state", "data": {}, "id": 1}
        )
        try:
            integration.manage(
                hass,
                types.SimpleNamespace(user=types.SimpleNamespace(is_admin=False)),
                {},
            )
        except Unauthorized:
            pass
        else:
            raise AssertionError
        targets, phone = load_profile("build")
        if not targets:
            targets = [("Panel", "panel", "https://example.org:8443/", "Plesk")] + [
                (f"Site {i}", "web", f"https://s{i}.example.org/", "") for i in range(5)
            ]
            phone = "mobile_app_lab"
        m = Monitor(":memory:", targets, phone)
        assert not any(t["enabled"] for t in m.targets.values())
        m.db.close()
        Path(td, "serverpulse_profile.json").write_text(
            json.dumps({"receiver": phone, "targets": targets})
        )
        entry = MagicMock()
        entry.entry_id = "lab"
        entry.data = {"receiver": phone}
        bridge = integration.Bridge(hass, entry)
        entry.runtime_data = bridge
        integration.er.async_get = MagicMock()
        integration.dr.async_get = MagicMock()
        await bridge.worker.start()
        try:
            hass.data[DOMAIN] = {"bridge": bridge}
            await backup.async_pre_backup(hass)
            assert (await bridge.worker.request("state", {}, [], "UTC"))["backup_active"]
            await backup.async_post_backup(hass)
            assert not (await bridge.worker.request("state", {}, [], "UTC"))["backup_active"]
            added = []
            await sensor.async_setup_entry(hass, entry, added.extend)
            await binary_sensor.async_setup_entry(hass, entry, added.extend)
            assert len(added) == 50, len(added)
            assert len({e.unique_id for e in added}) == 50
            for e in added:
                assert e.device_info and e.name
                _ = e.state, e.extra_state_attributes, e.available
            panel = next(t.key for t in added if t.row.get("kind") == "panel")
            for i, e in enumerate(added):
                field = e.field
                e.add_to_platform_start(
                    hass,
                    types.SimpleNamespace(
                        platform_name=DOMAIN, config_entry=entry, platform_data={}
                    ),
                    None,
                )
                e.entity_id = (
                    (
                        "binary_sensor."
                        if field in ("problem", "connection")
                        else "sensor."
                    )
                    + "lab_"
                    + field
                    + ("" if e.key == panel else "_" + str(i))
                )
                await e.add_to_platform_finish()
            assert len(hass.states.async_all()) == 50
            assert len(hass.states.async_all("sensor")) == 41
            assert len(hass.states.async_all("binary_sensor")) == 9

            def panel_state(status, alarm=None):
                updated = bridge.snapshot.copy()
                updated[panel] = dict(
                    updated[panel],
                    status=status,
                    alarm=alarm,
                    last=1800000001,
                    success=1800000000,
                    result={"days": 12, "ms": 241, "code": 200, "error": ""},
                )
                bridge.publish(updated)

            panel_state("Verfügbar")
            assert hass.states.get("sensor.lab_ms").state == "241"
            assert hass.states.get("sensor.lab_days").state == "12"
            assert hass.states.get("binary_sensor.lab_problem").state == "off"
            panel_state("Störung", 1800000001)
            assert hass.states.get("binary_sensor.lab_problem").state == "on"
            panel_state("Verfügbar")
            assert hass.states.get("binary_sensor.lab_problem").state == "off"
            assert hass.states.get("sensor.lab_status").state == "Verfügbar"
            print(
                "PASS Core backup hooks, flow, WS admin guard, 50 HA states, response time, TLS and problem off/on/off"
            )
        finally:
            await bridge.stop()


asyncio.run(run())
