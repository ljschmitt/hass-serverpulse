"""Quiesce SQLite while Home Assistant copies the configuration folder."""

from .const import DOMAIN


async def async_pre_backup(hass):
    """Finish pending writes before HA starts archiving files."""
    bridge = hass.data.get(DOMAIN, {}).get("bridge")
    if bridge and not bridge.stopped:
        await bridge.worker.set_backup(True)


async def async_post_backup(hass):
    """Resume after HA finishes copying, including failed backups."""
    bridge = hass.data.get(DOMAIN, {}).get("bridge")
    if bridge and not bridge.stopped:
        await bridge.worker.set_backup(False)
