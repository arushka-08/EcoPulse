"""Тіркелу, логин және пайдаланушыларды басқару."""
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import (ConflictError, ForbiddenError, NotFoundError,
                            UnauthorizedError)
from app.models import User
from app.services import coin_service
from app.schemas import Role, UserRegister
from app.security import DUMMY_HASH, hash_password, verify_password


def register_user(db: Session, data: UserRegister,
                  role: Role = Role.user) -> User:
    email = str(data.email).lower()
    username = data.username.lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise ConflictError("This email is already registered.")
    if db.scalar(select(User.id).where(User.username == username)):
        raise ConflictError("This username is already taken.")

    user = User(email=email, username=username,
                hashed_password=hash_password(data.password), role=role.value)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # бір мезгілде екі сұраныс (race condition)
        db.rollback()
        raise ConflictError("This email or username is already registered.")
    coin_service.award(db, user.id, "welcome")   # +10 EcoCoin сәлемдесу бонусы
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, identifier: str, password: str) -> User:
    """identifier = username НЕМЕСЕ email. Қате болса бірдей хабарлама (401)."""
    ident = identifier.strip().lower()
    user = db.scalar(select(User).where((User.email == ident) | (User.username == ident)))
    ok = verify_password(password, user.hashed_password if user else DUMMY_HASH)
    if user is None or not ok:
        raise UnauthorizedError("Incorrect username/email or password.")
    if not user.is_active:
        raise ForbiddenError("User account is disabled.")
    return user


def list_users(db: Session) -> list[User]:
    return list(db.scalars(select(User).order_by(User.id)))


def set_role(db: Session, user_id: int, role: Role, acting: User) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError(f"User {user_id} not found.")
    if user.id == acting.id:
        raise ConflictError("Administrators cannot change their own role.")
    user.role = role.value
    db.commit()
    db.refresh(user)
    return user
