"""Қайта қолданылатын FastAPI dependency-лер: ағымдағы user және рөл тексеру."""
from typing import Optional

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.exceptions import ForbiddenError, UnauthorizedError
from app.models import User
from app.permissions import is_admin
from app.security import decode_access_token

# auto_error=False: токен жоқ болса да бір ізді 401 қайтару үшін өзіміз көтереміз
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


def get_current_user(token: Optional[str] = Depends(oauth2_scheme),
                     db: Session = Depends(get_db)) -> User:
    """Authorization: Bearer <JWT> -> User. Қате болса 401 / 403."""
    if not token:
        raise UnauthorizedError("Not authenticated.")
    user_id = decode_access_token(token)
    user = db.get(User, user_id)
    if user is None:
        raise UnauthorizedError("User no longer exists.")
    if not user.is_active:
        raise ForbiddenError("User account is disabled.")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if not is_admin(user):
        raise ForbiddenError("Administrator privileges required.")
    return user
