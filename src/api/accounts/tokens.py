import hashlib
import hmac
import secrets
import uuid
from datetime import timedelta

import jwt
from django.conf import settings
from django.utils import timezone

ACCESS_TOKEN_TYPE = "access"
JWT_ALGORITHM = "HS256"


def issue_access_token(user_id, session_id):
    now = timezone.now()
    payload = {
        "sub": str(user_id),
        "sid": session_id and str(session_id),
        "typ": ACCESS_TOKEN_TYPE,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=settings.AUTH_ACCESS_TOKEN_SECONDS)).timestamp()),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=JWT_ALGORITHM)


def read_access_token(token):
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "iat", "exp"]},
        )
        if payload.get("typ") != ACCESS_TOKEN_TYPE:
            return None
        session_id = payload.get("sid")
        return uuid.UUID(payload["sub"]), session_id and uuid.UUID(session_id)
    except (jwt.PyJWTError, ValueError, TypeError):
        return None


def new_refresh_token():
    return secrets.token_urlsafe(32)


def hash_refresh_token(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def new_verification_code():
    return f"{secrets.randbelow(10**6):06d}"


def hash_verification_code(code):
    message = f"mm_verify:{code}".encode()
    return hmac.new(settings.SECRET_KEY.encode(), message, hashlib.sha256).hexdigest()


def new_verification_token():
    return secrets.token_urlsafe(32)


def hash_verification_token(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def same_hash(left, right):
    return hmac.compare_digest(left.encode(), right.encode())
