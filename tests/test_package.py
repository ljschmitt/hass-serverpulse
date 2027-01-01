import json
import struct
from zipfile import ZipFile

import package


def test_marketplace_package(tmp_path):
    component = package.COMP.as_posix()
    with ZipFile(package.bundle(tmp_path)) as archive:
        license_text = (package.ROOT / "LICENSE").read_bytes()
        assert license_text.startswith(b"MIT License")
        assert archive.read(f"{component}/LICENSE") == license_text
        manifest = json.loads(archive.read(f"{component}/manifest.json"))
        assert "computers_network.monitoring" in manifest["categories"]
        for prefix in ("", "dark_"):
            for suffix, size in (("", 256), ("@2x", 512)):
                data = archive.read(f"{component}/brand/{prefix}icon{suffix}.png")
                assert data.startswith(b"\x89PNG\r\n\x1a\n")
                assert struct.unpack_from(">II", data, 16) == (size, size)
