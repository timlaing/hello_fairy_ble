"""Version consistency checks."""

import json
from pathlib import Path

from custom_components.ha_hello_fairy_ble.api import PATCH_VERSION


def test_patch_version_matches_manifest() -> None:
    """PATCH_VERSION is derived from manifest.json, the single source."""
    manifest = (
        Path(__file__).parent.parent / "custom_components" / "ha_hello_fairy_ble" / "manifest.json"
    )
    version = json.loads(manifest.read_text(encoding="utf-8"))["version"]

    assert PATCH_VERSION == version
