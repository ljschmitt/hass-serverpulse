import pytest

from custom_components.serverpulse.model import Monitor

PHONE = "mobile_app_test_device"
SEEDS = [
    ("Plesk", "panel", "https://example.org:8443/login", "Plesk"),
    ("Server", "web", "https://example.org/", ""),
    ("Shop", "web", "https://shop.example.org/", ""),
    ("Blog", "web", "https://blog.example.org/", ""),
    ("Site", "web", "https://site.example.org/", ""),
    ("Cloud", "nextcloud", "https://cloud.example.org/status.php", ""),
]


class FakeHA:
    def __init__(self):
        self.zone = "Europe/Berlin"
        self.ready = True
        self.receivers = []
        self.sent = []

    async def push(self, receiver, title, message):
        if receiver not in self.receivers:
            raise RuntimeError("missing")
        self.sent.append((receiver, title, message))


@pytest.fixture
def m():
    obj = Monitor(":memory:", SEEDS, PHONE)
    yield obj
    obj.db.close()
