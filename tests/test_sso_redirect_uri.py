import pytest

from controlplane_api.utils import get_sso_redirect_uri, settings


@pytest.mark.parametrize(
    ("environment", "domain", "origin"),
    [
        ("development", "localhost", "http://localhost:3000"),
        ("development", "127.0.0.1", "http://127.0.0.1:3000"),
        ("development", "[::1]", "http://[::1]:3000"),
        ("development", None, "https://sso.example.test"),
        ("test", "preview.example.test", "https://preview.example.test"),
        ("production", "localhost", "https://localhost"),
        ("PRODUCTION", "localhost", "https://localhost"),
    ],
)
def test_sso_redirect_uri_transport(monkeypatch, environment, domain, origin):
    monkeypatch.setattr(settings, "fastapi_env", environment)
    monkeypatch.setattr(settings, "host_main_domain", "sso.example.test")
    assert get_sso_redirect_uri("oidc", domain) == f"{origin}/api/v1/account/sso/oidc/callback"
