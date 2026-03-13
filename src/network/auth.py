"""
PhoneFarming - Authentication & Security (T056-T058)

JWT authentication, API key management, and middleware.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
import time
from dataclasses import dataclass
from typing import Optional

import jwt

from src.core.config import load_config
from src.core.exceptions import PhoneFarmError

logger = logging.getLogger(__name__)

JWT_ALGORITHM = "HS256"


class AuthenticationError(PhoneFarmError):
    """Authentication failed."""
    pass


@dataclass
class TokenPayload:
    """JWT token payload."""
    sub: str           # subject (user ID or API key name)
    role: str          # admin / worker / viewer
    exp: float         # expiration timestamp
    iat: float         # issued at


class JWTManager:
    """
    JWT token management for API authentication.

    Usage:
        jwt_mgr = JWTManager(secret_key="your-secret")
        token = jwt_mgr.create_token("admin", role="admin")
        payload = jwt_mgr.verify_token(token)
    """

    def __init__(self, secret_key: str = "", expires_in: int = 86400):
        config = load_config()
        self._secret = secret_key or config.jwt_secret or secrets.token_hex(32)
        self._expires_in = expires_in

    def create_token(
        self,
        subject: str,
        role: str = "viewer",
        expires_in: Optional[int] = None,
    ) -> str:
        """Create a JWT token.

        Args:
            subject: User ID or API key name.
            role: User role (admin/worker/viewer).
            expires_in: Token lifetime in seconds.

        Returns:
            Encoded JWT string.
        """
        now = time.time()
        exp = now + (expires_in or self._expires_in)

        payload = {
            "sub": subject,
            "role": role,
            "iat": now,
            "exp": exp,
        }

        token = jwt.encode(payload, self._secret, algorithm=JWT_ALGORITHM)
        logger.debug("Created JWT for %s (role=%s, expires_in=%ds)", subject, role, expires_in or self._expires_in)
        return token

    def verify_token(self, token: str) -> TokenPayload:
        """Verify and decode a JWT token.

        Args:
            token: JWT string.

        Returns:
            TokenPayload with decoded claims.

        Raises:
            AuthenticationError: If token is invalid or expired.
        """
        try:
            payload = jwt.decode(token, self._secret, algorithms=[JWT_ALGORITHM])
            return TokenPayload(
                sub=payload["sub"],
                role=payload.get("role", "viewer"),
                exp=payload["exp"],
                iat=payload["iat"],
            )
        except jwt.ExpiredSignatureError:
            raise AuthenticationError("Token expired")
        except jwt.InvalidTokenError as exc:
            raise AuthenticationError(f"Invalid token: {exc}")

    def refresh_token(self, token: str) -> str:
        """Refresh a valid token with a new expiration.

        Args:
            token: Current JWT string.

        Returns:
            New JWT string.
        """
        payload = self.verify_token(token)
        return self.create_token(payload.sub, payload.role)


class APIKeyManager:
    """
    Simple API key management.

    Usage:
        key_mgr = APIKeyManager()
        key = key_mgr.generate("worker-node-1")
        valid = key_mgr.validate(key)
    """

    def __init__(self):
        self._keys: dict[str, dict] = {}  # key_hash → metadata

    def generate(self, name: str, role: str = "worker") -> str:
        """Generate a new API key.

        Args:
            name: Key name/description.
            role: Associated role.

        Returns:
            The raw API key string. Store it securely — it cannot be retrieved later.
        """
        raw_key = f"pf_{secrets.token_hex(24)}"
        key_hash = self._hash_key(raw_key)

        self._keys[key_hash] = {
            "name": name,
            "role": role,
            "created_at": time.time(),
        }

        logger.info("Generated API key '%s' (role=%s)", name, role)
        return raw_key

    def validate(self, raw_key: str) -> Optional[dict]:
        """Validate an API key.

        Args:
            raw_key: The raw API key string.

        Returns:
            Key metadata if valid, None otherwise.
        """
        key_hash = self._hash_key(raw_key)
        return self._keys.get(key_hash)

    def revoke(self, raw_key: str) -> bool:
        """Revoke an API key."""
        key_hash = self._hash_key(raw_key)
        if key_hash in self._keys:
            del self._keys[key_hash]
            return True
        return False

    @staticmethod
    def _hash_key(raw_key: str) -> str:
        return hashlib.sha256(raw_key.encode()).hexdigest()

    @property
    def key_count(self) -> int:
        return len(self._keys)
