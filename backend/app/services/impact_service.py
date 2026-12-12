"""WORKFLOW 7: пайдаланушының жеке үлесі ("Менің бағым").

Әр әрекет ұпай береді, ұпай өскен сайын өсімдік өседі:
  тұқым (seed) -> өскін (sprout) -> көшет (sapling) -> ағаш (tree) -> орман (forest).
Барлығы SQL COUNT агрегаттарымен есептеледі, бөлек кесте керек емес.
"""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Registration, Report, ReportConfirmation, User, Volunteer
from app.schemas import ReportStatus

POINTS = {"report": 5, "confirmation": 2, "own_resolved": 3, "task_resolved": 10, "event": 4}
LEVELS = [(0, "seed"), (10, "sprout"), (30, "sapling"), (70, "tree"), (150, "forest")]


def _count(db: Session, stmt) -> int:
    return db.scalar(stmt) or 0


def level_for(points: int) -> dict:
    idx = max(i for i, (need, _) in enumerate(LEVELS) if points >= need)
    cur_need, code = LEVELS[idx]
    nxt = LEVELS[idx + 1][0] if idx + 1 < len(LEVELS) else None
    progress = 1.0 if nxt is None else round((points - cur_need) / (nxt - cur_need), 3)
    return {"level": idx, "level_code": code, "next_level_points": nxt, "level_progress": progress}


def get_impact(db: Session, user: User) -> dict:
    reports = _count(db, select(func.count()).select_from(Report)
                     .where(Report.owner_id == user.id))
    own_resolved = _count(db, select(func.count()).select_from(Report)
                          .where(Report.owner_id == user.id,
                                 Report.status == ReportStatus.resolved.value))
    confirmations = _count(db, select(func.count()).select_from(ReportConfirmation)
                           .where(ReportConfirmation.user_id == user.id))
    volunteer_id = db.scalar(select(Volunteer.id).where(Volunteer.user_id == user.id))
    tasks_resolved = events = 0
    if volunteer_id is not None:
        tasks_resolved = _count(db, select(func.count()).select_from(Report)
                                .where(Report.assigned_volunteer_id == volunteer_id,
                                       Report.status == ReportStatus.resolved.value))
        events = _count(db, select(func.count()).select_from(Registration)
                        .where(Registration.volunteer_id == volunteer_id))

    points = (reports * POINTS["report"] + confirmations * POINTS["confirmation"]
              + own_resolved * POINTS["own_resolved"]
              + tasks_resolved * POINTS["task_resolved"] + events * POINTS["event"])

    # Белгілер (badges): мақсат пен ағымдағы прогресс
    badges = [
        ("first_seed", reports, 1),          # алғашқы хабарлама
        ("sharp_eye", confirmations, 5),     # 5 растау
        ("voice_heard", own_resolved, 1),    # хабарламаң шешілді
        ("guardian", reports, 5),            # 5 хабарлама
        ("team_player", events, 1),          # іс-шараға қатысу
        ("fixer", tasks_resolved, 1),        # мәселені өзің шештің
        ("forest_keeper", tasks_resolved, 5),
    ]
    return {
        "points": points,
        **level_for(points),
        "stats": {"reports": reports, "own_resolved": own_resolved,
                  "confirmations": confirmations, "tasks_resolved": tasks_resolved,
                  "events": events, "is_volunteer": volunteer_id is not None},
        "badges": [{"code": c, "value": min(v, t), "target": t, "earned": v >= t}
                   for c, v, t in badges],
    }
