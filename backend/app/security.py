"""Құпиясөзді хэштеу (bcrypt) және JWT access token жасау/тексеру."""
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt

from app.config import (ACCESS_TOKEN_EXPIRE_MINUTES, BCRYPT_ROUNDS,
                        JWT_ALGORITHM, SECRET_KEY)
from app.exceptions import UnauthorizedError


def hash_password(password: str) -> str:
    """Құпиясөзді salt-пен bcrypt хэшіне айналдырады (plain text сақталмайды)."""
    return bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    ).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:  # жарамсыз хэш немесе 72 байттан ұзын құпиясөз
        return False


# Пайдаланушы табылмағанда да хэш тексеріледі -> жауап уақыты бойынша
# "бұл логин бар екен" деп анықтауға болмайды (timing attack).
DUMMY_HASH = hash_password("timing-attack-protection")


def create_access_token(user_id: int,
                        expires_delta: Optional[timedelta] = None) -> str:
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta
                    if expires_delta is not None
                    else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    payload = {"sub": str(user_id), "iat": now, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> int:
    """Токеннен user_id қайтарады. Қате болса UnauthorizedError (401)."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[JWT_ALGORITHM],
                             options={"require": ["exp", "sub"]})
        return int(payload["sub"])
    except jwt.ExpiredSignatureError:
        raise UnauthorizedError("Token has expired.")
    except (jwt.PyJWTError, ValueError, KeyError):
        raise UnauthorizedError("Could not validate credentials.")
