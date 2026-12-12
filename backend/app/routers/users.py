"""Пайдаланушыларды басқару (тек administrator)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_admin
from app.models import User
from app.schemas import RoleUpdate, UserOut
from app.services import auth_service

router = APIRouter(prefix="/api/users", tags=["Users (admin)"],
                   dependencies=[Depends(require_admin)])


@router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db)):
    return auth_service.list_users(db)


@router.patch("/{user_id}/role", response_model=UserOut)
def change_role(user_id: int, item: RoleUpdate,
                admin: User = Depends(require_admin),
                db: Session = Depends(get_db)):
    return auth_service.set_role(db, user_id, item.role, admin)
