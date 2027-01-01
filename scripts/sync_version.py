"""Keep the installation manifest and panel in sync with Version."""

import argparse
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
folder = root / "custom_components" / "serverpulse"
version = (root / "Version").read_text().strip()
if not re.fullmatch(r"\d+\.\d+\.\d+(?:-(?:beta|rc)\.\d+)?", version):
    raise SystemExit("Invalid version")
parser = argparse.ArgumentParser()
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
for filename, pattern, template in [
    ("manifest.json", r'"version": "[^"]+"', '"version": "{}"'),
    ("const.py", r'VERSION = "[^"]+"', 'VERSION = "{}"'),
    ("frontend/panel.js", r"· v\d+\.\d+\.\d+(?:-(?:beta|rc)\.\d+)?", "· v{}"),
]:
    path = folder / filename
    text = path.read_text(encoding="utf-8")
    new, count = re.subn(pattern, template.format(version), text)
    if count != 1 or (args.check and text != new):
        raise SystemExit(f"Version mismatch in {filename}")
    if not args.check and text != new:
        path.write_text(new, encoding="utf-8", newline="\n")
print(version)
