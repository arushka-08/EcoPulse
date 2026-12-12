from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models import User
from app.schemas import (EventCreate, EventOut, EventUpdate, RegistrationOut,
                         RegistrationRequest, VolunteerOut)
from app.services import event_service as service

router = APIRouter(prefix="/api/events", tags=["Events"])


@router.get("", response_model=list[EventOut])
def list_events(
    city: Optional[str] = None,
    country: Optional[str] = None,
    q: Optional[str] = Query(None, description="Search in title / description"),
    upcoming_only: bool = False,
    available_only: bool = Query(False, description="Only events with free spots"),
    skip: int = Query(0, ge=0),
    limit: int = Query(1000, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    return service.list_events(db, city, country, q, upcoming_only,
                               available_only, skip, limit)


@router.get("/{event_id}", response_model=EventOut)
def get_event(event_id: int, db: Session = Depends(get_db)):
    return service.get_out(db, event_id)


@router.post("", response_model=EventOut, status_code=201,
             dependencies=[Depends(require_admin)])
def create_event(item: EventCreate, db: Session = Depends(get_db)):
    return service.create_event(db, item)


@router.patch("/{event_id}", response_model=EventOut,
              dependencies=[Depends(require_admin)])
def update_event(event_id: int, item: EventUpdate,
                 db: Session = Depends(get_db)):
    return service.update_event(db, event_id, item)


@router.delete("/{event_id}", dependencies=[Depends(require_admin)])
def delete_event(event_id: int, db: Session = Depends(get_db)):
    service.delete_event(db, event_id)
    return {"message": "Event deleted."}


@router.get("/{event_id}/volunteers", response_model=list[VolunteerOut],
            dependencies=[Depends(get_current_user)])
def event_volunteers(event_id: int, db: Session = Depends(get_db)):
    return service.list_event_volunteers(db, event_id)


@router.post("/{event_id}/registrations", response_model=RegistrationOut,
             status_code=201)
def register(event_id: int, item: RegistrationRequest,
             user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    return service.register_volunteer(db, event_id, item.volunteer_id, user)


@router.delete("/{event_id}/registrations/{volunteer_id}")
def unregister(event_id: int, volunteer_id: int,
               user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    service.unregister_volunteer(db, event_id, volunteer_id, user)
    return {"message": "Registration cancelled."}
