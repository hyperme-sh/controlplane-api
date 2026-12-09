import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from controlplane_api.service_cors import add_optional_service_cors


@pytest.mark.parametrize("setting, credentials", [("", False), ("*", False), ("https://client.test", True)])
def test_credentials_require_explicit_origins(monkeypatch, setting, credentials):
    monkeypatch.setenv("UNIT_CORS", setting)
    app = FastAPI()
    add_optional_service_cors(app, env_var="UNIT_CORS", default_origins=None)
    response = TestClient(app).options(
        "/", headers={"Origin": "https://client.test", "Access-Control-Request-Method": "GET"}
    )
    assert response.status_code == 200
    assert (response.headers.get("access-control-allow-credentials") == "true") is credentials
