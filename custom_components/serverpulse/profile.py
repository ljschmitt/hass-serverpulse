"""Local setup suggestions. Never served as frontend resources."""

import json
import re
from pathlib import Path

from .const import PROFILE


def load_profile(config_dir):
    for path in (Path(config_dir) / PROFILE, Path(__file__).with_name(PROFILE)):
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            return data.get("targets", []), data.get("receiver", "")
    return [], ""


def receivers(hass):
    return sorted(
        s
        for s in hass.services.async_services().get("notify", {})
        if re.fullmatch(r"mobile_app_[a-z0-9_]+", s)
    )
