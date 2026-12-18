"""Login, password hashing, and JWT tokens for agents and admins."""
import hashlib
import hmac
import logging
import re
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src import store
from src.config import ADMIN_EMAIL, ADMIN_NAME, ADMIN_PASSWORD, SECRET_KEY, TOKEN_EXPIRE_MINUTES

logger = logging.getLogger("brightcart.auth")

_PBKDF2_ITERATIONS = 240_000
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ROLES = ("admin", "agent")
MIN_PASSWORD_LENGTH = 8

bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Hash a password with PBKDF2-SHA256 and a random salt."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), _PBKDF2_ITERATIONS
    ).hex()
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    """Check a password against a stored PBKDF2 hash."""
    try:
        scheme, iterations, salt, expected = stored.split("$")
        if scheme != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt), int(iterations)
        ).hex()
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(digest, expected)


def validate_email(email: str) -> str:
    email = (email or "").strip().lower()
    if not EMAIL_RE.match(email):
        raise ValueError("Enter a valid email address.")
    return email


def validate_password(password: str) -> str:
    if len(password or "") < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must have at least {MIN_PASSWORD_LENGTH} characters.")
    return password


def create_token(user: dict) -> str:
    """Create a signed access token for a user."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user["id"]),
        "email": user["email"],
        "role": user["role"],
        "iat": now,
        "exp": now + timedelta(minutes=TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired login. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def authenticate(email: str, password: str) -> dict | None:
    """Return the public user dict when the email and password are correct."""
    record = store.get_user_with_hash(email)
    if not record or not record.get("is_active"):
        return None
    if not verify_password(password, record["password_hash"]):
        return None
    return {k: v for k, v in record.items() if k != "password_hash"}


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in to continue.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = decode_token(credentials.credentials)
    try:
        user_id = int(payload.get("sub", ""))
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Invalid login token.") from exc
    user = store.get_user(user_id)
    if not user or not user.get("is_active"):
        raise HTTPException(status_code=401, detail="This account is inactive.")
    return user


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access is required.")
    return user


def bootstrap_admin() -> dict | None:
    """Create the first admin account when the users table is empty."""
    if store.count_users() > 0:
        return None
    password = ADMIN_PASSWORD
    generated = False
    if not password:
        password = store.random_password()
        generated = True
    user = store.create_user(ADMIN_EMAIL, ADMIN_NAME, hash_password(password), role="admin")
    if generated:
        logger.warning(
            "Created first admin account %s with generated password: %s (set ADMIN_PASSWORD to choose it)",
            user["email"],
            password,
        )
    else:
        logger.info("Created first admin account: %s", user["email"])
    return user
