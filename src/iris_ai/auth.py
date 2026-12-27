"""Password authentication and short-lived HS256 access tokens for IRIS."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PBKDF2_ITERATIONS = 310_000
ACCESS_TOKEN_TTL_SECONDS = 900
USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.@-]{3,128}$")


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _auth_secret() -> bytes:
    secret = os.getenv("IRIS_AUTH_SECRET", "").encode("utf-8")
    if len(secret) < 32:
        raise RuntimeError("IRIS_AUTH_SECRET must contain at least 32 characters")
    return secret


def issue_access_token(user_id: str, now: int | None = None) -> tuple[str, int]:
    issued = int(time.time()) if now is None else int(now)
    expires = issued + ACCESS_TOKEN_TTL_SECONDS
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"iss": "iris-ai", "sub": user_id, "iat": issued, "exp": expires}
    signing_input = f"{_b64encode(json.dumps(header, separators=(',', ':')).encode())}.{_b64encode(json.dumps(payload, separators=(',', ':')).encode())}"
    signature = hmac.new(_auth_secret(), signing_input.encode("ascii"), hashlib.sha256).digest()
    return f"{signing_input}.{_b64encode(signature)}", ACCESS_TOKEN_TTL_SECONDS


def verify_access_token(token: str, now: int | None = None) -> str:
    try:
        header_part, payload_part, signature_part = token.split(".")
        signing_input = f"{header_part}.{payload_part}"
        expected = hmac.new(_auth_secret(), signing_input.encode("ascii"), hashlib.sha256).digest()
        supplied = _b64decode(signature_part)
        if not hmac.compare_digest(expected, supplied):
            raise ValueError("invalid signature")
        header = json.loads(_b64decode(header_part))
        payload: dict[str, Any] = json.loads(_b64decode(payload_part))
        current = int(time.time()) if now is None else int(now)
        if header.get("alg") != "HS256" or header.get("typ") != "JWT":
            raise ValueError("invalid token header")
        if payload.get("iss") != "iris-ai" or not isinstance(payload.get("sub"), str):
            raise ValueError("invalid token claims")
        if not payload["sub"] or int(payload.get("exp", 0)) <= current:
            raise ValueError("expired token")
        if int(payload.get("iat", current + 1)) > current + 30:
            raise ValueError("token issued in the future")
        return payload["sub"]
    except (ValueError, TypeError, KeyError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError("invalid or expired bearer token") from exc


class AuthStore:
    def __init__(self, database_path: str | Path | None = None) -> None:
        configured = database_path or os.getenv("IRIS_MEMORY_DB", "data/iris_memory.sqlite3")
        self.database_path = str(configured)
        if self.database_path != ":memory:":
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS auth_users (
                    user_id TEXT PRIMARY KEY,
                    password_salt BLOB NOT NULL,
                    password_hash BLOB NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database_path)
        db.row_factory = sqlite3.Row
        return db

    @staticmethod
    def _normalize_username(username: str) -> str:
        value = username.strip().lower()
        if not USERNAME_RE.fullmatch(value):
            raise ValueError("username must be 3-128 characters and use letters, numbers, ., _, @ or -")
        return value

    def register(self, username: str, password: str) -> str:
        user_id = self._normalize_username(username)
        if len(password) < 12 or len(password) > 256:
            raise ValueError("password must be between 12 and 256 characters")
        salt = secrets.token_bytes(16)
        password_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
        created_at = datetime.now(timezone.utc).isoformat()
        try:
            with self._connect() as db:
                db.execute(
                    "INSERT INTO auth_users(user_id,password_salt,password_hash,created_at) VALUES(?,?,?,?)",
                    (user_id, salt, password_hash, created_at),
                )
        except sqlite3.IntegrityError as exc:
            raise ValueError("account already exists") from exc
        return user_id

    def authenticate(self, username: str, password: str) -> str | None:
        try:
            user_id = self._normalize_username(username)
        except ValueError:
            return None
        with self._connect() as db:
            row = db.execute(
                "SELECT password_salt,password_hash FROM auth_users WHERE user_id=?",
                (user_id,),
            ).fetchone()
        if row is None:
            # Perform a dummy derivation to reduce username enumeration timing differences.
            hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), b"iris-dummy-salt", PBKDF2_ITERATIONS)
            return None
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), row["password_salt"], PBKDF2_ITERATIONS)
        return user_id if hmac.compare_digest(candidate, row["password_hash"]) else None
