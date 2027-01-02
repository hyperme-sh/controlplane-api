"""Load optional tenant-pack operator plugin declarations from disk."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

_REGISTRY_PATH_ENV = "CONTROLPLANE_API_OPERATOR_PLUGINS_REGISTRY_PATH"


def load_extension_plugins() -> list[dict[str, Any]]:
    raw = os.environ.get(_REGISTRY_PATH_ENV, "").strip()
    if not raw:
        return []
    path = Path(raw).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"operator plugin registry not found: {path}")
    doc = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(doc, list):
        raise ValueError("operator plugin registry must be a JSON array")
    for row in doc:
        if not isinstance(row, dict):
            raise ValueError("operator plugin registry entries must be objects")
    return doc