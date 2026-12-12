"""WORKFLOW 3 (аналитика): платформа бойынша жиынтық статистика (SQL агрегаттар)."""
from datetime import timezone
from typing import Optional

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import Event, Registration, Report, Volunteer
from app.schemas import Category, ReportStatus


def _count(db: Session, model) -> int:
    return db.scalar(select(func.count()).select_from(model)) or 0


def get_stats(db: Session) -> dict:
    by_status = {s.value: 0 for s in ReportStatus}
    rows = db.execute(select(Report.status, func.count()).group_by(Report.status))
    for status, n in rows:
        by_status[status] = n
    return {
        "reports_total": sum(by_status.values()),
        "reports_by_status": by_status,
        "volunteers_total": _count(db, Volunteer),
        "events_total": _count(db, Event),
        "registrations_total": _count(db, Registration),
    }


# ---------- WORKFLOW 6: қала экологиясының "денсаулығы" (Eco Index) ----------
HOTSPOT_CELL_DEG = 0.01   # ~1.1 км тор: бір ұяшыққа түскен мәселелер = бір "ошақ"
LOAD_LIMIT = 40           # ашық мәселелердің severity қосындысы осыдан асса -> load_score = 0


def _aware(dt):
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def eco_index(resolution_rate: float, open_load: int,
              avg_hours: Optional[float], total: int) -> int:
    """0..100. 45% - шешілген үлесі, 35% - ашық мәселелер ауырлығы, 20% - шешу жылдамдығы."""
    res = resolution_rate if total else 1.0
    load = 1 - min(1.0, open_load / LOAD_LIMIT)
    if avg_hours is None:
        speed = 0.5
    else:  # 24 сағатқа дейін = 1.0, 14 күн және одан көп = 0.0
        speed = max(0.0, min(1.0, 1 - (avg_hours - 24) / (14 * 24 - 24)))
    return round(100 * (0.45 * res + 0.35 * load + 0.20 * speed))


def get_insights(db: Session, city: Optional[str] = None) -> dict:
    where = [func.lower(Report.city) == city.lower()] if city else []
    active = Report.status != ReportStatus.resolved.value

    # SQL агрегаттар: санат және ауырлық бойынша
    by_category = {c.value: {"total": 0, "open": 0} for c in Category}
    for cat, total, open_n in db.execute(
            select(Report.category, func.count(),
                   func.sum(case((active, 1), else_=0)))
            .where(*where).group_by(Report.category)):
        by_category[cat] = {"total": total, "open": int(open_n or 0)}
    by_severity = {str(i): 0 for i in range(1, 6)}
    for sev, n in db.execute(select(Report.severity, func.count())
                             .where(*where, active).group_by(Report.severity)):
        by_severity[str(sev)] = n
    open_load = int(db.scalar(select(func.coalesce(func.sum(Report.severity), 0))
                              .where(*where, active)) or 0)

    total = sum(v["total"] for v in by_category.values())
    resolved_rows = db.execute(select(Report.created_at, Report.resolved_at)
                               .where(*where, Report.status == ReportStatus.resolved.value,
                                      Report.resolved_at.is_not(None))).all()
    resolved_n = db.scalar(select(func.count()).select_from(Report)
                           .where(*where, Report.status == ReportStatus.resolved.value)) or 0
    hours = [(_aware(r) - _aware(c)).total_seconds() / 3600 for c, r in resolved_rows]
    avg_hours = round(sum(hours) / len(hours), 1) if hours else None
    rate = round(resolved_n / total, 3) if total else 0.0

    # Ошақтар (hotspots): шешілмеген мәселелерді ~1 км торға топтау
    cells: dict = {}
    for rid, lat, lng, sev, cat in db.execute(
            select(Report.id, Report.lat, Report.lng, Report.severity, Report.category)
            .where(*where, active, Report.lat.is_not(None))):
        key = (round(lat / HOTSPOT_CELL_DEG), round(lng / HOTSPOT_CELL_DEG))
        c = cells.setdefault(key, {"lat": 0.0, "lng": 0.0, "ids": [], "sev": 0, "cats": {}})
        c["lat"] += lat; c["lng"] += lng; c["ids"].append(rid); c["sev"] += sev
        c["cats"][cat] = c["cats"].get(cat, 0) + 1
    hotspots = sorted(({
        "lat": round(c["lat"] / len(c["ids"]), 5), "lng": round(c["lng"] / len(c["ids"]), 5),
        "count": len(c["ids"]), "open": len(c["ids"]), "severity_sum": c["sev"],
        "top_category": max(c["cats"], key=c["cats"].get), "report_ids": c["ids"],
    } for c in cells.values()), key=lambda h: (-h["severity_sum"], -h["count"]))[:6]

    # Волонтерлер рейтингі: шешілген мәселе = 10, іс-шара = 4, қазір орындап жатқаны = 2
    vwhere = [func.lower(Volunteer.city) == city.lower()] if city else []
    res_cnt = dict(db.execute(select(Report.assigned_volunteer_id, func.count())
                              .where(Report.status == ReportStatus.resolved.value)
                              .group_by(Report.assigned_volunteer_id)).all())
    act_cnt = dict(db.execute(select(Report.assigned_volunteer_id, func.count())
                              .where(Report.status == ReportStatus.in_progress.value)
                              .group_by(Report.assigned_volunteer_id)).all())
    ev_cnt = dict(db.execute(select(Registration.volunteer_id, func.count())
                             .group_by(Registration.volunteer_id)).all())
    board = []
    for v in db.scalars(select(Volunteer).where(*vwhere)):
        r, a, e = res_cnt.get(v.id, 0), act_cnt.get(v.id, 0), ev_cnt.get(v.id, 0)
        board.append({"volunteer_id": v.id, "name": v.name, "city": v.city,
                      "resolved": r, "events": e, "active": a,
                      "points": 10 * r + 4 * e + 2 * a})
    board.sort(key=lambda x: (-x["points"], x["name"]))

    return {
        "city": city, "eco_index": eco_index(rate, open_load, avg_hours, total),
        "resolution_rate": rate, "avg_resolution_hours": avg_hours,
        "open_severity_load": open_load, "by_category": by_category,
        "by_severity": by_severity, "hotspots": hotspots, "leaderboard": board[:8],
    }
