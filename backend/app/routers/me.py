from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas import ImpactOut
from app.services import impact_service

router = APIRouter(prefix="/api/me", tags=["Me"])


@router.get("/impact", response_model=ImpactOut)
def my_impact(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Жеке үлес: ұпайлар, деңгей (тұқым -> орман), белгілер."""
    return impact_service.get_impact(db, user)
