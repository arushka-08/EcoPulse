from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models import User
from app.schemas import (AssignRequest, CandidateOut, Category, NearbyReport,
                         ReportCreate, ReportOut, ReportStatus, ReportUpdate)
from app.services import report_service as service

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("", response_model=list[ReportOut])
def list_reports(
    status: Optional[ReportStatus] = None,
    category: Optional[Category] = None,
    city: Optional[str] = None,
    q: Optional[str] = Query(None, description="Search in title / description"),
    skip: int = Query(0, ge=0),
    limit: int = Query(1000, ge=1, le=1000),
    sort: Literal["newest", "priority"] = "newest",
    db: Session = Depends(get_db),
):
    return service.list_reports(db, status, category, city, q, skip, limit, sort)


# Статикалық жолдар /{report_id}-ден бұрын тұруы керек
@router.get("/nearby", response_model=list[NearbyReport])
def nearby_reports(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius: float = Query(service.DUPLICATE_RADIUS_M, gt=0, le=5000,
                          description="Radius in metres"),
    category: Optional[Category] = None,
    db: Session = Depends(get_db),
):
    """Хабарлама жібермес бұрын: жақын маңда дәл осы мәселе бар ма?"""
    return service.find_nearby(db, lat, lng, radius, category)


@router.get("/confirmed-by-me", response_model=list[int])
def confirmed_by_me(user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    return service.confirmed_by(db, user)


@router.get("/{report_id}", response_model=ReportOut)
def get_report(report_id: int, db: Session = Depends(get_db)):
    return service.get_or_404(db, report_id)


@router.post("", response_model=ReportOut, status_code=201)
def create_report(item: ReportCreate, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    return service.create_report(db, item, user)


@router.patch("/{report_id}", response_model=ReportOut)
def update_report(report_id: int, item: ReportUpdate,
                  user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    return service.update_report(db, report_id, item, user)


@router.delete("/{report_id}")
def delete_report(report_id: int, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    service.delete_report(db, report_id, user)
    return {"message": "Report deleted."}


@router.post("/{report_id}/assign", response_model=ReportOut,
             dependencies=[Depends(require_admin)])
def assign_volunteer(report_id: int, item: AssignRequest,
                     db: Session = Depends(get_db)):
    return service.assign_volunteer(db, report_id, item.volunteer_id)


@router.patch("/{report_id}/resolve", response_model=ReportOut)
def resolve_report(report_id: int, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    return service.resolve_report(db, report_id, user)


@router.patch("/{report_id}/reopen", response_model=ReportOut,
              dependencies=[Depends(require_admin)])
def reopen_report(report_id: int, db: Session = Depends(get_db)):
    return service.reopen_report(db, report_id)


@router.post("/{report_id}/confirm", response_model=ReportOut)
def confirm_report(report_id: int, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    """"Мен де көрдім": басқа тұрғын мәселенің шын екенін растайды -> priority өседі."""
    return service.confirm_report(db, report_id, user)


@router.delete("/{report_id}/confirm", response_model=ReportOut)
def unconfirm_report(report_id: int, user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    return service.unconfirm_report(db, report_id, user)


@router.get("/{report_id}/candidates", response_model=list[CandidateOut],
            dependencies=[Depends(require_admin)])
def assignment_candidates(report_id: int, db: Session = Depends(get_db)):
    return service.assignment_candidates(db, report_id)
