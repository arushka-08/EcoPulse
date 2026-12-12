"""Авторизация ережелері (рөл + resource ownership).

Рөлдер:
  * user  - тек өз ресурстарын өзгертеді/өшіреді (report, волонтер профилі, өз тіркеуі)
  * admin - барлығын басқарады (іс-шаралар, report тағайындау, кез келген ресурс)
"""
from app.exceptions import ForbiddenError
from app.models import User
from app.schemas import Role


def is_admin(user: User) -> bool:
    return user.role == Role.admin.value


def ensure_owner_or_admin(owner_id, user: User, message: str) -> None:
    """Иесі де емес, admin де емес болса 403 көтереді."""
    if is_admin(user):
        return
    if owner_id is None or owner_id != user.id:
        raise ForbiddenError(message)
