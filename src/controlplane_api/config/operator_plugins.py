"""Default operator plugin declarations for the current deployment."""
from typing import Any

from controlplane_api.config.operator_plugin_extensions import load_extension_plugins

_BUILTIN_PLUGINS: list[dict[str, Any]] = [
    {
        "id": "hypermesh.aiuditor",
        "network": "hypermesh",
        "title": "AIuditor",
        "kind": "builtin",
        "reads": [
            "/api/v1/aiuditor/meta",
            "/api/v1/aiuditor/connections",
            "/api/v1/aiuditor/violations",
            "/api/v1/aiuditor/suite",
        ],
        "actions": ["violation_create", "approval_resolve", "suite_edit"],
        "permission": "operator:support",
        "program_actions": ["suite_edit"],
    },
    {
        "id": "hypermesh.models",
        "network": "hypermesh",
        "title": "Models",
        "kind": "builtin",
        "reads": [
            "app_configuration.model_name",
            "/api/v1/hypermesh/catalog",
            "/api/v1/aiuditor/suite",
            "/api/v1/aiuditor/envelopes",
        ],
        "actions": ["suite_edit"],
        "permission": "operator:support",
        "program_actions": ["suite_edit"],
    },
    {
        "id": "hypermesh.hosts",
        "network": "hypermesh",
        "title": "Hosts",
        "kind": "builtin",
        "reads": ["/api/v1/hypermesh/devices"],
        "actions": [
            "sell_pause",
            "schedule_hold",
            "schedule_restore",
            "deenroll",
            "enroll_token",
        ],
        "permission": "operator:support",
        "resolve_actions": ["schedule_hold", "schedule_restore"],
    },
    {
        "id": "hypermesh.aimmune",
        "network": "hypermesh",
        "title": "AImmune",
        "kind": "builtin",
        "reads": [
            "/api/v1/auditor/v0/tickets/{id}",
            "/api/v1/grants/v0/grants/{id}",
        ],
        "actions": ["ticket_resolve", "grant_resolve", "grant_revoke"],
        "permission": "operator:resolve",
    },
]


def _merge_plugin_registries() -> list[dict[str, Any]]:
    merged = [dict(row) for row in _BUILTIN_PLUGINS]
    seen = {row["id"] for row in merged}
    for row in load_extension_plugins():
        plugin_id = row.get("id")
        if not isinstance(plugin_id, str) or not plugin_id.strip():
            raise ValueError("extension plugin id is required")
        if plugin_id in seen:
            raise ValueError(f"duplicate operator plugin id: {plugin_id}")
        seen.add(plugin_id)
        merged.append(dict(row))
    return merged


PLUGINS: list[dict[str, Any]] = _merge_plugin_registries()

