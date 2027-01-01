import importlib.util
from importlib.metadata import requires
import pkgutil
import importlib
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from controlplane_api import health, version


def test_all_public_modules_import_without_legacy_services():
    import controlplane_api
    for module in pkgutil.walk_packages(controlplane_api.__path__, controlplane_api.__name__ + '.'):
        importlib.import_module(module.name)
    for name in ('api', 'hypermesh_service', 'user_service', 'aiuditor_service'):
        assert importlib.util.find_spec(name) is None


@pytest.mark.parametrize('name,ref', [
    ('controlplane-identity', 'v0.16.0'),
    ('controlplane-events', 'v0.1.2'),
])
def test_dependency_metadata(name, ref):
    dep, = [d for d in requires('controlplane-api') if d.startswith(name + ' ')]
    assert dep == f'{name} @ git+https://github.com/hyperme-sh/{name}.git@{ref}'


def test_identity_uses_shared_settings(monkeypatch):
    from controlplane_api.config import settings
    from controlplane_identity.configuration import settings as identity
    monkeypatch.setattr(settings, 'api_key_exchange_jwt_secret', 'package-test-secret')
    assert identity.usable_api_key_exchange_secret() == settings.usable_api_key_exchange_secret()


def test_settings_schema_contains_no_cache_or_broker_fields():
    from controlplane_api.config import Settings

    for name, field in Settings.model_fields.items():
        values = (name, field.alias, field.validation_alias, field.serialization_alias, field.default)
        assert all(term not in repr(values).lower() for term in ("redis", "celery", "azure_service_bus")), name


@pytest.mark.parametrize("source", ["environment", "dotenv"])
def test_retired_transport_cannot_select_event_consumer(monkeypatch, tmp_path, source):
    from unittest.mock import Mock
    from controlplane_api.config import Settings
    from controlplane_events import http_consumer

    names = ("AZURE_SERVICE_BUS_CONNECTION_STRING", "AZURE_SERVICE_BUS_SUBSCRIPTION")
    dotenv = None
    if source == "dotenv":
        dotenv = tmp_path / ".env"
        dotenv.write_text("".join(f"{name}=retired\n" for name in names) + "OTHER_SETTING=kept\n")
    else:
        for name in names:
            monkeypatch.setenv(name, "retired")
    settings = Settings(_env_file=dotenv)
    assert not {key.upper() for key in settings.model_dump()}.intersection(names)
    if dotenv:
        assert settings.other_setting == "kept"

    engine = Mock()
    monkeypatch.setattr(http_consumer, "create_async_engine", engine)
    consumer = http_consumer.HttpRoutingConsumer(settings.database_url, {})
    engine.assert_called_once_with(http_consumer.normalize_async_url(settings.database_url), pool_pre_ping=True)
    assert consumer.engine is engine.return_value
    assert any(route.path == "/internal/events" and "POST" in route.methods
               for route in http_consumer.consumer_router().routes)


def test_plain_health_and_version_http(monkeypatch):
    for key in ('CPEDGE_HYPERMESH_SERVICE_URL', 'GIT_SHA', 'SOURCE_SHA', 'HYPERMESH_SOURCE_SHA', 'BUILT_AT', 'SPANOPTICON_IMAGE_DIGEST', 'IMAGE_DIGEST'):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv('SERVICE_NAME', 'api-wheel-test')
    app = FastAPI()
    app.include_router(health.router, prefix='/api/v1')
    app.include_router(version.router)
    with TestClient(app) as client:
        assert client.get('/api/v1/health/').json() == {'status': 'Ok'}
        assert client.get('/version').json() == {'service': 'api-wheel-test', 'git_sha': 'unknown', 'built_at': 'unknown'}


@pytest.mark.parametrize('reachable,status', [(True, 200), (False, 503)])
def test_catalog_health_controls_http_status(monkeypatch, reachable, status):
    monkeypatch.setenv('CPEDGE_HYPERMESH_SERVICE_URL', 'https://catalog.invalid')
    seen = []
    def probe(url):
        seen.append(url)
        return reachable
    monkeypatch.setattr(health, 'hypermesh_catalog_reachable', probe)
    app = FastAPI()
    app.include_router(health.router)
    with TestClient(app) as client:
        response = client.get('/health/')
    assert response.status_code == status
    assert seen == ['https://catalog.invalid']


def test_catalog_network_failure_is_unhealthy(monkeypatch):
    import urllib.error
    def fail(*args, **kwargs):
        raise urllib.error.URLError('offline')
    monkeypatch.setattr(health.urllib.request, 'urlopen', fail)
    assert health.hypermesh_catalog_reachable('https://catalog.invalid') is False


def test_version_filters_secrets_and_uses_valid_fallback():
    sha = 'a' * 40
    assert version.version_payload({'SERVICE_NAME': 'Example', 'GIT_SHA': 'bad', 'SOURCE_SHA': sha,
        'BUILT_AT': '2026-11-02T00:00:00Z', 'JWT_SECRET': 'never-output'}) == {
        'service': 'example', 'git_sha': sha, 'built_at': '2026-11-02T00:00:00Z'}


def test_events_dependency_and_metrics_load():
    from controlplane_api import metrics
    from controlplane_events.store import delivery_counts_sync
    from sqlalchemy import create_engine, text
    assert metrics.HTTP_REQUESTS is not None
    engine = create_engine('sqlite://')
    try:
        with engine.connect() as connection:
            connection.execute(text('CREATE TABLE controlplane_event_deliveries (status TEXT)'))
            assert delivery_counts_sync(connection) == (0, 0)
    finally:
        engine.dispose()


def test_health_schema_example_and_supported_testclient():
    import starlette.testclient
    from controlplane_api.dtos.health import HealthCheckResponseDto
    assert starlette.testclient.httpx.__name__ == "httpx2"
    assert HealthCheckResponseDto.model_json_schema() == {
        "properties": {"status": {"example": "Ok", "title": "Status", "type": "string"}},
        "required": ["status"], "title": "HealthCheckResponseDto", "type": "object",
    }
    app = FastAPI()
    app.include_router(health.router)
    with TestClient(app) as client:
        schema = client.get("/openapi.json").json()["components"]["schemas"]["HealthCheckResponseDto"]
        assert schema["properties"]["status"]["example"] == "Ok"
