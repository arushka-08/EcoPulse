from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas import (VolunteerCreate, VolunteerDetail, VolunteerOut,
                         VolunteerUpdate)
from app.services import volunteer_service as service

# Волонтер деректерінде email бар -> барлық endpoint тіркелген пайдаланушыға ғана
router = APIRouter(prefix="/api/volunteers", tags=["Volunteers"],
                   dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[VolunteerOut])
def list_volunteers(
    city: Optional[str] = None,
    country: Optional[str] = None,
    q: Optional[str] = Query(None, description="Search in name / skills"),
    skip: int = Query(0, ge=0),
    limit: int = Query(1000, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    return service.list_volunteers(db, city, country, q, skip, limit)


@router.get("/me", response_model=VolunteerOut)
def my_profile(user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    """Ағымдағы пайдаланушының волонтер профилі (жоқ болса 404)."""
    return service.get_for_user(db, user)


@router.get("/{volunteer_id}", response_model=VolunteerDetail)
def get_volunteer(volunteer_id: int, db: Session = Depends(get_db)):
    return service.get_detail(db, volunteer_id)


@router.post("", response_model=VolunteerOut, status_code=201)
def create_volunteer(item: VolunteerCreate, user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    return service.create_volunteer(db, item, user)


@router.patch("/{volunteer_id}", response_model=VolunteerOut)
def update_volunteer(volunteer_id: int, item: VolunteerUpdate,
                     user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    return service.update_volunteer(db, volunteer_id, item, user)


@router.delete("/{volunteer_id}")
def delete_volunteer(volunteer_id: int, user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    service.delete_volunteer(db, volunteer_id, user)
    return {"message": "Volunteer deleted."}
