"""Волонтерлерге қатысты бизнес-логика (SQLAlchemy session арқылы)."""
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import ConflictError, NotFoundError
from app.models import Report, User, Volunteer
from app.permissions import ensure_owner_or_admin
from app.schemas import ReportStatus, VolunteerCreate, VolunteerUpdate


def get_or_404(db: Session, volunteer_id: int, lock: bool = False) -> Volunteer:
    volunteer = db.get(Volunteer, volunteer_id, with_for_update=lock)
    if volunteer is None:
        raise NotFoundError(f"Volunteer {volunteer_id} not found.")
    return volunteer


def active_report_ids(db: Session, volunteer_id: int) -> list[int]:
    stmt = select(Report.id).where(
        Report.assigned_volunteer_id == volunteer_id,
        Report.status == ReportStatus.in_progress.value,
    ).order_by(Report.id)
    return list(db.scalars(stmt))


def list_volunteers(db: Session, city: Optional[str], country: Optional[str],
                    q: Optional[str], skip: int, limit: int) -> list[Volunteer]:
    stmt = select(Volunteer)
    if city:
        stmt = stmt.where(func.lower(Volunteer.city) == city.lower())
    if country:
        stmt = stmt.where(func.lower(Volunteer.country) == country.lower())
    if q:
        like = f"%{q}%"
        stmt = stmt.where(Volunteer.name.ilike(like) | Volunteer.skills.ilike(like))
    stmt = stmt.order_by(Volunteer.id.desc()).offset(skip).limit(limit)
    return list(db.scalars(stmt))


def get_detail(db: Session, volunteer_id: int) -> dict:
    v = get_or_404(db, volunteer_id)
    return {
        "id": v.id, "name": v.name, "email": v.email, "country": v.country,
        "city": v.city, "skills": v.skills, "user_id": v.user_id,
        "created_at": v.created_at,
        "active_reports": active_report_ids(db, volunteer_id),
        "events": sorted(r.event_id for r in v.registrations),
    }


def get_for_user(db: Session, user: User) -> Volunteer:
    volunteer = db.scalar(select(Volunteer).where(Volunteer.user_id == user.id))
    if volunteer is None:
        raise NotFoundError("You do not have a volunteer profile yet.")
    return volunteer


def create_volunteer(db: Session, data: VolunteerCreate, user: User) -> Volunteer:
    """Ағымдағы user үшін волонтер профилін жасайды (бір user = бір профиль)."""
    if db.scalar(select(Volunteer.id).where(Volunteer.user_id == user.id)):
        raise ConflictError("You already have a volunteer profile.")
    if db.scalar(select(Volunteer.id).where(Volunteer.email == user.email)):
        raise ConflictError("A volunteer with this email already exists.")
    volunteer = Volunteer(name=data.name, email=user.email, country=data.country,
                          city=data.city, skills=data.skills, user_id=user.id)
    db.add(volunteer)
    try:
        db.commit()
    except IntegrityError:  # бір мезгілде екі сұраныс келген жағдай (race condition)
        db.rollback()
        raise ConflictError("You already have a volunteer profile.")
    db.refresh(volunteer)
    return volunteer


def update_volunteer(db: Session, volunteer_id: int,
                     data: VolunteerUpdate, user: User) -> Volunteer:
    volunteer = get_or_404(db, volunteer_id)
    ensure_owner_or_admin(volunteer.user_id, user,
                          "You can only edit your own volunteer profile.")
    for field, value in data.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(volunteer, field, value)
    db.commit()
    db.refresh(volunteer)
    return volunteer


def delete_volunteer(db: Session, volunteer_id: int, user: User) -> None:
    volunteer = get_or_404(db, volunteer_id, lock=True)
    ensure_owner_or_admin(volunteer.user_id, user,
                          "You can only delete your own volunteer profile.")
    active = active_report_ids(db, volunteer_id)
    if active:
        raise ConflictError(
            f"Volunteer has active reports {active}. "
            "Resolve or reassign them before deleting."
        )
    # Тұтастық: аяқталған report-тардан сілтемені алу (FK = NULL),
    # тіркеулер cascade арқылы өшеді
    for report in volunteer.reports:
        report.assigned_volunteer_id = None
    db.flush()
    db.delete(volunteer)
    db.commit()
