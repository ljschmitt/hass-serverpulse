"""Set up a single installation from Devices & Services."""

import probatio as vol
from homeassistant import config_entries
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN, TITLE
from .model import recipients
from .profile import load_profile, receivers


class ServerPulseFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            return self.async_create_entry(
                title=TITLE,
                data={"receiver": recipients(user_input.get("receiver", []))},
            )
        _, preferred = await self.hass.async_add_executor_job(
            load_profile, self.hass.config.config_dir
        )
        preferred = recipients(preferred)
        options = {
            name: name.removeprefix("mobile_app_").replace("_", " ").upper()
            for name in receivers(self.hass)
        }
        for name in preferred:
            if name not in options:
                options[name] = (
                    name.removeprefix("mobile_app_").replace("_", " ").upper() + " (?)"
                )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Optional("receiver", default=preferred): cv.multi_select(options)}
            ),
        )
