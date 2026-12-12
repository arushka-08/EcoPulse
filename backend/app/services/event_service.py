"""Іс-шаралар және волонтерді іс-шараға тіркеу."""
from datetime import date
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models import Event, Registration, User, Volunteer
from app.permissions import ensure_owner_or_admin
from app.schemas import EventCreate, EventUpdate
from app.services import volunteer_service


def registered_count(db: Session, event_id: int) -> int:
    return db.scalar(select(func.count()).select_from(Registration)
                     .where(Registration.event_id == event_id)) or 0


def to_out(event: Event, count: int) -> dict:
    return {
        "id": event.id, "title": event.title, "description": event.description,
        "city": event.city, "country": event.country,
        "event_date": event.event_date, "lat": event.lat, "lng": event.lng,
        "capacity": event.capacity, "registered_count": count,
        "spots_left": event.capacity - count,
    }


def get_or_404(db: Session, event_id: int, lock: bool = False) -> Event:
    event = db.get(Event, event_id, with_for_update=lock)
    if event is None:
        raise NotFoundError(f"Event {event_id} not found.")
    return event


def get_out(db: Session, event_id: int) -> dict:
    event = get_or_404(db, event_id)
    return to_out(event, registered_count(db, event_id))


def list_events(db: Session, city: Optional[str], country: Optional[str],
                q: Optional[str], upcoming_only: bool, available_only: bool,
                skip: int, limit: int) -> list[dict]:
    counts = (select(Registration.event_id.label("event_id"),
                     func.count().label("cnt"))
              .group_by(Registration.event_id).subquery())
    cnt = func.coalesce(counts.c.cnt, 0)
    stmt = select(Event, cnt).outerjoin(counts, counts.c.event_id == Event.id)
    if city:
        stmt = stmt.where(func.lower(Event.city) == city.lower())
    if country:
        stmt = stmt.where(func.lower(Event.country) == country.lower())
    if q:
        like = f"%{q}%"
        stmt = stmt.where(Event.title.ilike(like) | Event.description.ilike(like))
    if upcoming_only:
        stmt = stmt.where(Event.event_date >= date.today())
    if available_only:
        stmt = stmt.where(cnt < Event.capacity)
    stmt = stmt.order_by(Event.event_date, Event.id).offset(skip).limit(limit)
    return [to_out(e, c) for e, c in db.execute(stmt).all()]


def create_event(db: Session, data: EventCreate) -> dict:
    if data.event_date < date.today():
        raise BusinessRuleError("Event date cannot be in the past.")
    event = Event(**data.model_dump())
    db.add(event)
    db.commit()
    db.refresh(event)
    return to_out(event, 0)


def update_event(db: Session, event_id: int, data: EventUpdate) -> dict:
    event = get_or_404(db, event_id, lock=True)
    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    count = registered_count(db, event_id)
    if "event_date" in changes and changes["event_date"] < date.today():
        raise BusinessRuleError("Event date cannot be moved to the past.")
    if "capacity" in changes and changes["capacity"] < count:
        raise ConflictError(
            f"Capacity cannot be lower than registered volunteers ({count})."
        )
    for field, value in changes.items():
        setattr(event, field, value)
    db.commit()
    db.refresh(event)
    return to_out(event, count)


def delete_event(db: Session, event_id: int) -> None:
    event = get_or_404(db, event_id, lock=True)
    if registered_count(db, event_id) > 0:
        raise ConflictError("Event has registered volunteers. Unregister them first.")
    db.delete(event)
    db.commit()


# ---------- WORKFLOW 2: волонтерді іс-шараға тіркеу ----------
def register_volunteer(db: Session, event_id: int, volunteer_id: int,
                       user: User) -> dict:
    event = get_or_404(db, event_id, lock=True)  # сыйымдылықты қатар тексеруден қорғау
    volunteer = volunteer_service.get_or_404(db, volunteer_id)
    ensure_owner_or_admin(volunteer.user_id, user,
                          "You can only register your own volunteer profile.")

    if event.event_date < date.today():
        raise BusinessRuleError("Cannot register for a past event.")
    if db.get(Registration, (event_id, volunteer_id)) is not None:
        raise ConflictError("Volunteer is already registered for this event.")
    if registered_count(db, event_id) >= event.capacity:
        raise ConflictError("Event is full.")

    registration = Registration(event_id=event_id, volunteer_id=volunteer_id)
    db.add(registration)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError("Volunteer is already registered for this event.")
    db.refresh(registration)
    return {
        "event_id": event_id, "volunteer_id": volunteer_id,
        "registered_at": registration.registered_at,
        "message": "Volunteer registered successfully.",
    }


def unregister_volunteer(db: Session, event_id: int, volunteer_id: int,
                         user: User) -> None:
    get_or_404(db, event_id)
    registration = db.get(Registration, (event_id, volunteer_id))
    if registration is None:
        raise NotFoundError("This volunteer is not registered for the event.")
    ensure_owner_or_admin(registration.volunteer.user_id, user,
                          "You can only cancel your own registration.")
    db.delete(registration)
    db.commit()


def list_event_volunteers(db: Session, event_id: int) -> list[Volunteer]:
    get_or_404(db, event_id)
    stmt = (select(Volunteer).join(Registration,
                                   Registration.volunteer_id == Volunteer.id)
            .where(Registration.event_id == event_id).order_by(Volunteer.id))
    return list(db.scalars(stmt))
