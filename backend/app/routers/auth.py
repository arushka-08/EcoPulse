"""Тіркелу, логин, ағымдағы пайдаланушы."""
from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas import Token, UserOut, UserRegister
from app.security import create_access_token
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: UserRegister, db: Session = Depends(get_db)):
    """Жаңа аккаунт. Email/username бар болса 409, валидация қатесі 422."""
    return auth_service.register_user(db, data)


@router.post("/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(),
          db: Session = Depends(get_db)):
    """OAuth2 password flow (form-data). `username` өрісіне username НЕМЕСЕ email жазуға болады.
    Сәтті болса JWT access token қайтарады; қате болса 401."""
    user = auth_service.authenticate(db, form.username, form.password)
    return Token(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
