"""User authentication and session token management using PBKDF2-HMAC-SHA256."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass


@dataclass(slots=True)
class UserRecord:
    """Stored user credential record."""

    username: str
    salt_hex: str
    password_hash_hex: str


class AuthService:
    """Handles user registration, password verification, and session tokens."""

    ITERATIONS = 120_000

    def __init__(self) -> None:
        self._users: dict[str, UserRecord] = {}
        self._sessions: dict[str, str] = {}

    @classmethod
    def _hash_password(cls, password: str, salt: bytes) -> str:
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            cls.ITERATIONS,
        )
        return digest.hex()

    def register(self, username: str, password: str) -> UserRecord:
        """Register a new user with a randomly generated 16-byte salt."""
        clean_user = username.strip().lower()
        if len(clean_user) < 3:
            raise ValueError("Username must be at least 3 characters.")
        if len(password) < 8:
            raise ValueError("Password must be at least 8 characters.")
        if clean_user in self._users:
            raise ValueError(f"User '{clean_user}' already exists.")

        salt = secrets.token_bytes(16)
        record = UserRecord(
            username=clean_user,
            salt_hex=salt.hex(),
            password_hash_hex=self._hash_password(password, salt),
        )
        self._users[clean_user] = record
        return record

    def login(self, username: str, password: str) -> str:
        """Verify user credentials and issue a random session token."""
        clean_user = username.strip().lower()
        record = self._users.get(clean_user)
        if record is None:
            raise PermissionError("Invalid username or password.")

        candidate_hash = self._hash_password(password, bytes.fromhex(record.salt_hex))
        if not hmac.compare_digest(candidate_hash, record.password_hash_hex):
            raise PermissionError("Invalid username or password.")

        token = secrets.token_urlsafe(32)
        self._sessions[token] = clean_user
        return token

    def verify_token(self, token: str) -> str | None:
        """Return authenticated username for a token, or None if invalid."""
        return self._sessions.get(token)
