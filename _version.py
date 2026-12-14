"""Build-time version source for pyproject.toml (not shipped with the integration).

Setuptools reads ``__version__`` from this module when building the project
metadata. The value is loaded from ``manifest.json`` so the release version
is declared in exactly one place; this module is stdlib-only so setuptools
can import it in an isolated build env without the integration's deps.
"""

import json
from pathlib import Path

__version__ = str(
    json.loads(
        (
            Path(__file__).parent / "custom_components" / "ha_hello_fairy_ble" / "manifest.json"
        ).read_text(encoding="utf-8")
    )["version"]
)
