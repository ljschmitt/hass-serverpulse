"""Package only the allowlisted integration files. Local settings stay outside."""

import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
COMP = Path("custom_components/serverpulse")
FILES = [
    "__init__.py",
    "backup.py",
    "binary_sensor.py",
    "config_flow.py",
    "const.py",
    "entity.py",
    "integration.py",
    "model.py",
    "probe.py",
    "profile.py",
    "runtime.py",
    "sensor.py",
    "storage.py",
    "worker.py",
    "frontend/panel.js",
    "frontend/card.js",
    "strings.json",
    "translations/de.json",
    "translations/en.json",
    "manifest.json",
]


def bundle():
    version = (ROOT / "Version").read_text().strip()
    outdir = ROOT / "build"
    outdir.mkdir(exist_ok=True)
    name = "ServerPulse-" + version + ".zip"
    files = {(COMP / f).as_posix(): (ROOT / COMP / f).read_bytes() for f in FILES}
    for path, blob in files.items():
        if path.endswith(".json"):
            json.loads(blob)
        if path.endswith(".py"):
            compile(blob, path, "exec")
        if b"SUPERVISOR_TOKEN" in blob or b"HA_TOKEN" in blob:
            raise ValueError(path)
    with ZipFile(outdir / name, "w", ZIP_DEFLATED) as z:
        for path, blob in files.items():
            z.writestr(path, blob)
    with ZipFile(outdir / name) as z:
        assert not z.testzip() and set(z.namelist()) == set(files)
        assert all(z.read(path) == blob for path, blob in files.items())
    print(name, len(files))


if __name__ == "__main__":
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/sync_version.py"), "--check"], check=True
    )
    bundle()
