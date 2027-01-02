"""Tenant-pack operator plugin registry loading (no HTTP)."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from controlplane_api.config.operator_plugin_extensions import load_extension_plugins


def test_load_extension_plugins_empty_by_default(monkeypatch) -> None:
    monkeypatch.delenv("CONTROLPLANE_API_OPERATOR_PLUGINS_REGISTRY_PATH", raising=False)
    assert load_extension_plugins() == []


def test_load_extension_plugins_reads_fixture(monkeypatch) -> None:
    fixture = Path(__file__).with_name("fixtures") / "pack_operator_plugins.json"
    monkeypatch.setenv("CONTROLPLANE_API_OPERATOR_PLUGINS_REGISTRY_PATH", str(fixture))
    rows = load_extension_plugins()
    assert len(rows) == 1
    assert rows[0]["id"] == "tenant-example-console"