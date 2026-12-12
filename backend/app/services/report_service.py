"""Report өмірлік циклі: Open -> In Progress -> Resolved (-> Open).

Нақты өмірдегі мәселелер және шешімдері:
  * Бір қоқыс үйіндісі туралы 10 адам 10 хабарлама жазады  -> дубликат тексеру (100 м радиус),
    оның орнына бар хабарламаны "растау" (confirm) ұсынылады.
  * Қай мәселені бірінші шешу керек?  -> priority = severity, растаулар саны және жасы.
  * Кімді жіберу керек?  -> candidates: сол қаладағы, жүктемесі аз, дағдысы сәйкес волонтер.
"""
import math
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.exceptions import (BusinessRuleError, ConflictError, ForbiddenError,
                            NotFoundError)
from app.models import Report, ReportConfirmation, User, Volunteer
from app.services import coin_service
from app.permissions import ensure_owner_or_admin, is_admin
from app.schemas import ReportCreate, ReportStatus, ReportUpdate
from app.services import volunteer_service

MAX_ACTIVE_REPORTS_PER_VOLUNTEER = 3
DUPLICATE_RADIUS_M = 100          # осы радиуста бірдей санаттағы ашық мәселе = дубликат
EARTH_RADIUS_M = 6_371_000

# Санат -> волонтер дағдыларындағы кілт сөздер (EN / RU / KK)
SKILL_KEYWORDS = {
    "Waste": ["clean", "waste", "recycl", "уборк", "мусор", "тазал", "қоқыс"],
    "Air": ["air", "monitor", "sensor", "воздух", "ауа"],
    "Water": ["water", "river", "lake", "вод", "рек", "су", "өзен"],
    "Green space": ["plant", "tree", "garden", "посад", "дерев", "ағаш", "отырғыз"],
    "Other": [],
}


def haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Жер бетіндегі екі нүктенің арақашықтығы (метр)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def get_or_404(db: Session, report_id: int, lock: bool = False) -> Report:
    report = db.get(Report, report_id, with_for_update=lock)
    if report is None:
        raise NotFoundError(f"Report {report_id} not found.")
    return report


def list_reports(db: Session, status: Optional[ReportStatus],
                 category: Optional[str], city: Optional[str], q: Optional[str],
                 skip: int, limit: int, sort: str = "newest") -> list[Report]:
    stmt = select(Report).options(selectinload(Report.confirmations_rel))
    if status:
        stmt = stmt.where(Report.status == ReportStatus(status).value)
    if category:
        stmt = stmt.where(Report.category == getattr(category, "value", category))
    if city:
        stmt = stmt.where(func.lower(Report.city) == city.lower())
    if q:
        like = f"%{q}%"
        stmt = stmt.where(Report.title.ilike(like) | Report.description.ilike(like))
    if sort == "priority":
        # priority Python-да есептеледі (жас + растаулар), сондықтан сұрыптау да осында
        items = sorted(db.scalars(stmt.order_by(Report.id.desc())),
                       key=lambda r: r.priority, reverse=True)
        return items[skip:skip + limit]
    stmt = stmt.order_by(Report.id.desc()).offset(skip).limit(limit)
    return list(db.scalars(stmt))


def find_nearby(db: Session, lat: float, lng: float, radius_m: float,
                category: Optional[str] = None, active_only: bool = True) -> list[dict]:
    """Радиус ішіндегі хабарламалар, жақынынан алысына қарай.
    Алдымен SQL-де шаршы (bounding box) бойынша сүземіз - индекс жұмыс істейді,
    содан кейін Python-да нақты қашықтықты (haversine) есептейміз."""
    dlat = radius_m / 111_320
    dlng = radius_m / (111_320 * max(0.01, math.cos(math.radians(lat))))
    stmt = (select(Report).options(selectinload(Report.confirmations_rel))
            .where(Report.lat.between(lat - dlat, lat + dlat),
                   Report.lng.between(lng - dlng, lng + dlng)))
    if category:
        stmt = stmt.where(Report.category == getattr(category, "value", category))
    if active_only:
        stmt = stmt.where(Report.status != ReportStatus.resolved.value)
    out = []
    for r in db.scalars(stmt):
        d = haversine_m(lat, lng, r.lat, r.lng)
        if d <= radius_m:
            out.append((d, r))
    out.sort(key=lambda x: x[0])
    return [{**_report_dict(r), "distance_m": round(d)} for d, r in out]


def _report_dict(r: Report) -> dict:
    return {
        "id": r.id, "title": r.title, "description": r.description,
        "category": r.category, "city": r.city, "country": r.country,
        "lat": r.lat, "lng": r.lng, "status": r.status,
        "assigned_volunteer_id": r.assigned_volunteer_id, "owner_id": r.owner_id,
        "created_at": r.created_at, "resolved_at": r.resolved_at,
        "severity": r.severity, "confirmations": r.confirmations, "priority": r.priority,
    }


def create_report(db: Session, data: ReportCreate, owner: User) -> Report:
    if data.lat is not None:
        dupes = find_nearby(db, data.lat, data.lng, DUPLICATE_RADIUS_M, data.category)
        if dupes:
            d = dupes[0]
            raise ConflictError(
                f"Similar report #{d['id']} \"{d['title']}\" is already open "
                f"{d['distance_m']} m away. Confirm it instead of creating a duplicate.")
    report = Report(
        owner_id=owner.id,
        title=data.title, description=data.description,
        category=data.category.value, city=data.city, country=data.country,
        lat=data.lat, lng=data.lng, status=ReportStatus.open.value,
        severity=data.severity,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def update_report(db: Session, report_id: int, data: ReportUpdate,
                  user: User) -> Report:
    report = get_or_404(db, report_id)
    ensure_owner_or_admin(report.owner_id, user,
                          "You can only edit your own reports.")
    if report.status == ReportStatus.resolved.value:
        raise ConflictError("Resolved report cannot be edited. Reopen it first.")
    for field, value in data.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(report, field, getattr(value, "value", value))
    db.commit()
    db.refresh(report)
    return report


def delete_report(db: Session, report_id: int, user: User) -> None:
    report = get_or_404(db, report_id)
    ensure_owner_or_admin(report.owner_id, user,
                          "You can only delete your own reports.")
    if report.status == ReportStatus.in_progress.value:
        raise ConflictError("Report is in progress. Resolve it before deleting.")
    db.delete(report)
    db.commit()


# ---------- WORKFLOW 1: report-ты волонтерге тағайындау ----------
def assign_volunteer(db: Session, report_id: int, volunteer_id: int) -> Report:
    report = get_or_404(db, report_id, lock=True)
    volunteer = volunteer_service.get_or_404(db, volunteer_id, lock=True)

    if report.status != ReportStatus.open.value:
        raise ConflictError(
            f"Only 'Open' reports can be assigned (current: {report.status})."
        )
    if volunteer.city.lower() != report.city.lower():
        raise BusinessRuleError(
            "Volunteer can only take reports from their own city "
            f"({volunteer.city} != {report.city})."
        )
    active = volunteer_service.active_report_ids(db, volunteer_id)
    if len(active) >= MAX_ACTIVE_REPORTS_PER_VOLUNTEER:
        raise ConflictError(
            f"Volunteer already has {MAX_ACTIVE_REPORTS_PER_VOLUNTEER} active reports."
        )

    report.assigned_volunteer_id = volunteer_id
    report.status = ReportStatus.in_progress.value
    db.commit()
    db.refresh(report)
    return report


def resolve_report(db: Session, report_id: int, user: User) -> Report:
    """Аяқтай алады: admin немесе report тағайындалған волонтердің иесі."""
    report = get_or_404(db, report_id, lock=True)
    if not is_admin(user):
        assignee = (db.get(Volunteer, report.assigned_volunteer_id)
                    if report.assigned_volunteer_id else None)
        if assignee is None or assignee.user_id != user.id:
            raise ForbiddenError(
                "Only an administrator or the assigned volunteer can resolve this report.")
    if report.status != ReportStatus.in_progress.value:
        raise ConflictError(
            "Only reports 'In Progress' can be resolved. Assign a volunteer first."
        )
    report.status = ReportStatus.resolved.value
    report.resolved_at = datetime.now(timezone.utc)
    vol = db.get(Volunteer, report.assigned_volunteer_id) if report.assigned_volunteer_id else None
    coin_service.on_resolved(db, report, vol.user_id if vol else None)   # EcoCoin кэшбэк
    db.commit()
    db.refresh(report)
    return report


def reopen_report(db: Session, report_id: int) -> Report:
    report = get_or_404(db, report_id, lock=True)
    if report.status != ReportStatus.resolved.value:
        raise ConflictError("Only resolved reports can be reopened.")
    report.status = ReportStatus.open.value
    report.assigned_volunteer_id = None
    report.resolved_at = None
    db.commit()
    db.refresh(report)
    return report


# ---------- WORKFLOW 4: тұрғындардың растауы (crowd verification) ----------
def confirm_report(db: Session, report_id: int, user: User) -> Report:
    report = get_or_404(db, report_id)
    if report.owner_id == user.id:
        raise BusinessRuleError("You cannot confirm your own report.")
    if report.status == ReportStatus.resolved.value:
        raise ConflictError("This report is already resolved.")
    db.add(ReportConfirmation(report_id=report_id, user_id=user.id))
    try:
        db.flush()
    except IntegrityError:  # (report_id, user_id) PRIMARY KEY -> екінші рет растау
        db.rollback()
        raise ConflictError("You have already confirmed this report.")
    count = db.scalar(select(func.count()).select_from(ReportConfirmation)
                      .where(ReportConfirmation.report_id == report_id))
    coin_service.on_confirmed(db, report, user, count)      # EcoCoin кэшбэк
    db.commit()
    db.refresh(report)
    return report


def unconfirm_report(db: Session, report_id: int, user: User) -> Report:
    report = get_or_404(db, report_id)
    row = db.get(ReportConfirmation, (report_id, user.id))
    if row is None:
        raise NotFoundError("You have not confirmed this report.")
    db.delete(row)
    db.commit()
    db.refresh(report)
    return report


def confirmed_by(db: Session, user: User) -> list[int]:
    return list(db.scalars(select(ReportConfirmation.report_id)
                           .where(ReportConfirmation.user_id == user.id)
                           .order_by(ReportConfirmation.report_id)))


# ---------- WORKFLOW 5: диспетчер - кімді жіберген дұрыс? ----------
def assignment_candidates(db: Session, report_id: int) -> list[dict]:
    """Сол қаладағы волонтерлер: алдымен дағдысы сәйкес, сосын жүктемесі аз."""
    report = get_or_404(db, report_id)
    vols = db.scalars(select(Volunteer)
                      .where(func.lower(Volunteer.city) == report.city.lower()))
    counts = dict(db.execute(
        select(Report.assigned_volunteer_id, func.count())
        .where(Report.status == ReportStatus.in_progress.value,
               Report.assigned_volunteer_id.is_not(None))
        .group_by(Report.assigned_volunteer_id)).all())
    resolved = dict(db.execute(
        select(Report.assigned_volunteer_id, func.count())
        .where(Report.status == ReportStatus.resolved.value,
               Report.assigned_volunteer_id.is_not(None))
        .group_by(Report.assigned_volunteer_id)).all())
    words = SKILL_KEYWORDS.get(report.category, [])
    out = []
    for v in vols:
        active = counts.get(v.id, 0)
        skills = (v.skills or "").lower()
        out.append({
            "id": v.id, "name": v.name, "city": v.city, "skills": v.skills or "",
            "active_reports": active, "resolved_reports": resolved.get(v.id, 0),
            "skill_match": any(w in skills for w in words),
            "available": active < MAX_ACTIVE_REPORTS_PER_VOLUNTEER,
        })
    out.sort(key=lambda c: (not c["available"], not c["skill_match"],
                            c["active_reports"], -c["resolved_reports"]))
    return out
