"""ServerPulse. Home Assistant owns the integration lifetime."""

from .const import DOMAIN


async def async_setup_entry(hass, entry):
    from .integration import setup

    return await setup(hass, entry)


async def async_unload_entry(hass, entry):
    from .integration import unload

    return await unload(hass, entry)


async def async_remove_entry(hass, entry):
    from pathlib import Path

    def remove_files():
        for suffix in ("", "-journal", "-wal", "-shm"):
            Path(
                hass.config.path(
                    ".storage", f"{DOMAIN}.{entry.entry_id}.sqlite{suffix}"
                )
            ).unlink(missing_ok=True)

    await hass.async_add_executor_job(remove_files)
