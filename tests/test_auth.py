"""
Tests for src.network.auth — JWTManager, APIKeyManager.
"""

import time
import pytest
from unittest.mock import patch, MagicMock
from dataclasses import dataclass


@dataclass
class _MockCfg:
    jwt_secret: str = "test-jwt-secret-key"


@pytest.fixture(autouse=True)
def _patch_config():
    """Patch load_config for every test in this module."""
    with patch("src.network.auth.load_config", return_value=_MockCfg()):
        yield


from src.network.auth import JWTManager, APIKeyManager, AuthenticationError, TokenPayload


class TestJWTManager:
    """JWT create / verify / refresh."""

    def test_create_token_returns_string(self):
        mgr = JWTManager(secret_key="my-secret")
        token = mgr.create_token("admin", role="admin")
        assert isinstance(token, str)
        assert len(token) > 10

    def test_verify_token_success(self):
        mgr = JWTManager(secret_key="my-secret")
        token = mgr.create_token("user1", role="worker")
        payload = mgr.verify_token(token)
        assert isinstance(payload, TokenPayload)
        assert payload.sub == "user1"
        assert payload.role == "worker"
        assert payload.exp > time.time()

    def test_verify_expired_token(self):
        mgr = JWTManager(secret_key="my-secret")
        token = mgr.create_token("user1", expires_in=-1)
        with pytest.raises(AuthenticationError, match="[Ee]xpired"):
            mgr.verify_token(token)

    def test_verify_tampered_token(self):
        mgr = JWTManager(secret_key="my-secret")
        token = mgr.create_token("user1")
        tampered = token[:-5] + "XXXXX"
        with pytest.raises(AuthenticationError):
            mgr.verify_token(tampered)

    def test_verify_wrong_secret(self):
        mgr1 = JWTManager(secret_key="secret-A")
        mgr2 = JWTManager(secret_key="secret-B")
        token = mgr1.create_token("user1")
        with pytest.raises(AuthenticationError):
            mgr2.verify_token(token)

    def test_refresh_token(self):
        mgr = JWTManager(secret_key="my-secret")
        original = mgr.create_token("admin", role="admin")
        time.sleep(0.01)  # ensure different iat
        refreshed = mgr.refresh_token(original)
        assert refreshed != original
        payload = mgr.verify_token(refreshed)
        assert payload.sub == "admin"
        assert payload.role == "admin"

    def test_custom_expiry(self):
        mgr = JWTManager(secret_key="my-secret")
        token = mgr.create_token("user1", expires_in=10)
        payload = mgr.verify_token(token)
        remaining = payload.exp - time.time()
        assert remaining <= 10
        assert remaining > 0

    def test_default_secret_from_config(self):
        mgr = JWTManager()  # should use config.jwt_secret
        token = mgr.create_token("test")
        payload = mgr.verify_token(token)
        assert payload.sub == "test"


class TestAPIKeyManager:
    """API key generation / validation / revocation."""

    def test_generate_key(self):
        mgr = APIKeyManager()
        key = mgr.generate("worker-1")
        assert key.startswith("pf_")
        assert len(key) > 10

    def test_validate_valid_key(self):
        mgr = APIKeyManager()
        key = mgr.generate("worker-1", role="worker")
        result = mgr.validate(key)
        assert result is not None
        assert result["name"] == "worker-1"
        assert result["role"] == "worker"

    def test_validate_invalid_key(self):
        mgr = APIKeyManager()
        assert mgr.validate("pf_invalid_key_1234567890") is None

    def test_revoke_key(self):
        mgr = APIKeyManager()
        key = mgr.generate("temp-key")
        assert mgr.revoke(key) is True
        assert mgr.validate(key) is None

    def test_revoke_nonexistent_key(self):
        mgr = APIKeyManager()
        assert mgr.revoke("pf_nonexistent") is False

    def test_key_count(self):
        mgr = APIKeyManager()
        assert mgr.key_count == 0
        mgr.generate("k1")
        mgr.generate("k2")
        assert mgr.key_count == 2

    def test_multiple_keys_independent(self):
        mgr = APIKeyManager()
        key1 = mgr.generate("k1", role="admin")
        key2 = mgr.generate("k2", role="viewer")

        r1 = mgr.validate(key1)
        r2 = mgr.validate(key2)
        assert r1["role"] == "admin"
        assert r2["role"] == "viewer"

    def test_revoke_does_not_affect_others(self):
        mgr = APIKeyManager()
        key1 = mgr.generate("k1")
        key2 = mgr.generate("k2")
        mgr.revoke(key1)
        assert mgr.validate(key2) is not None
        assert mgr.key_count == 1
