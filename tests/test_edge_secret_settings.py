"""Current edge settings and startup validation."""
import logging
import secrets
import pytest
from controlplane_api.config import Settings, _PUBLISHED_API_KEY_SECRETS

CURRENT = 'API_KEY_EXCHANGE_JWT_SECRET'
INTERNAL = 'API_KEYS_INTERNAL_TOKEN'


def valid(**overrides):
    values = {CURRENT: secrets.token_hex(24), INTERNAL: secrets.token_hex(24)}
    return Settings(_env_file=None, **(values | overrides))


@pytest.mark.parametrize('name', [CURRENT, INTERNAL])
@pytest.mark.parametrize('bad', ['', 'x'*31, *_PUBLISHED_API_KEY_SECRETS,
    'dev-'+'x'*48, 'laptop-'+'x'*48, 'replace-with'+'x'*48])
def test_weak_values_refused_without_disclosure(name, bad, caplog):
    settings=valid(**{name:bad})
    with pytest.raises(ValueError, match=name) as caught:
        settings.require_edge_secrets()
    with caplog.at_level(logging.ERROR):
        logging.getLogger(__name__).error('Startup refused: %s', caught.value)
    if bad:
        assert bad not in str(caught.value)
        assert bad not in caplog.text
        assert bad not in repr(settings)


def test_defaults_strict_and_explicit_opt_out():
    with pytest.raises(ValueError, match=CURRENT):
        Settings(_env_file=None, **{CURRENT:'', INTERNAL:''}).require_edge_secrets()
    Settings(_env_file=None, EDGE_SECRETS_REQUIRED=False, **{CURRENT:'', INTERNAL:''}).require_edge_secrets()
    valid().require_edge_secrets()


def test_reused_secrets_refused():
    value = secrets.token_hex(24)
    with pytest.raises(ValueError, match=INTERNAL):
        valid(**{CURRENT: value, INTERNAL: value}).require_edge_secrets()


def test_previous_environment_values_ignored(monkeypatch):
    for name in (CURRENT, INTERNAL):
        monkeypatch.setenv(name + "_PREVIOUS", secrets.token_hex(24))
        assert name.lower() + "_previous" not in Settings.model_fields
    settings = valid()
    settings.require_edge_secrets()
    assert settings.usable_api_key_exchange_secrets() == (settings.api_key_exchange_jwt_secret,)
    assert settings.usable_api_keys_internal_tokens() == (settings.api_keys_internal_token,)
    missing = valid(**{CURRENT: "", INTERNAL: ""})
    assert missing.usable_api_key_exchange_secrets() == (None,)
    assert missing.usable_api_keys_internal_tokens() == (None,)


def test_bound_identity_rejects_previous_secret(monkeypatch):
    import uuid
    from controlplane_identity import configuration
    from controlplane_identity.security.api_key_exchange_jwt import mint_api_key_session_jwt, try_decode_api_key_session_jwt
    previous=secrets.token_hex(24)
    monkeypatch.setattr(configuration, '_configured', valid(**{CURRENT:previous}))
    token=mint_api_key_session_jwt(key_record_id=uuid.uuid4(), tenant_id=uuid.uuid4(), scopes=['chat'])
    assert try_decode_api_key_session_jwt(token)
    monkeypatch.setenv(CURRENT + "_PREVIOUS", previous)
    monkeypatch.setattr(configuration, '_configured', valid())
    assert try_decode_api_key_session_jwt(token) is None


def test_database_url_default_carries_no_credential(monkeypatch):
    monkeypatch.delenv('DATABASE_URL', raising=False)
    default = Settings(_env_file=None, **{CURRENT: '', INTERNAL: ''}).database_url
    assert '@' not in default and default.startswith('postgresql+asyncpg://')


def test_database_url_comes_from_the_environment(monkeypatch):
    monkeypatch.setenv('DATABASE_URL', 'postgresql+asyncpg://app@db.example:5432/tenant')
    assert Settings(_env_file=None, **{CURRENT: '', INTERNAL: ''}).database_url == 'postgresql+asyncpg://app@db.example:5432/tenant'
