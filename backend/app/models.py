"""SQLAlchemy модельдері (кестелер мен байланыстар).

Байланыстар:
  * User      1 --- 1 Volunteer     (volunteers.user_id, UNIQUE: бір аккаунт = бір профиль)
  * User      1 --- N Report        (reports.owner_id: report-ты кім жасады)
  * Volunteer 1 --- N Report        (report.assigned_volunteer_id, one-to-many)
  * Volunteer N --- N Event         (registrations кестесі арқылы, many-to-many)
  * User      N --- N Report        (report_confirmations: "мен де көрдім" растаулары)
"""
from datetime import date, datetime, timezone
from typing import Optional

from sqlalchemy import (Boolean, CheckConstraint, Date, DateTime, Float,
                        ForeignKey, Integer, String, Text, UniqueConstraint, true)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Аккаунт. Құпиясөз ешқашан plain text болып сақталмайды (bcrypt хэш)."""
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('user', 'admin')", name="role_valid"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    username: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(
        String(10), nullable=False, default="user", server_default="user")
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow)


class Volunteer(Base):
    __tablename__ = "volunteers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    country: Mapped[str] = mapped_column(String(80), nullable=False)
    city: Mapped[str] = mapped_column(String(80), nullable=False)
    skills: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    # Профиль иесі (бір user -> бір волонтер профилі). NULL = ескі/иесіз профиль.
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow)

    # one-to-many: волонтерге тағайындалған report-тар
    reports: Mapped[list["Report"]] = relationship(back_populates="volunteer")
    # many-to-many (association object): волонтер өшсе, тіркеулері де өшеді
    registrations: Mapped[list["Registration"]] = relationship(
        back_populates="volunteer", cascade="all, delete-orphan")


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (
        CheckConstraint("status IN ('Open', 'In Progress', 'Resolved')",
                        name="status_valid"),
        CheckConstraint("category IN ('Waste', 'Air', 'Water', 'Green space', 'Other')",
                        name="category_valid"),
        CheckConstraint("lat IS NULL OR (lat BETWEEN -90 AND 90)", name="lat_range"),
        CheckConstraint("lng IS NULL OR (lng BETWEEN -180 AND 180)", name="lng_range"),
        CheckConstraint(
            "(lat IS NULL AND lng IS NULL) OR (lat IS NOT NULL AND lng IS NOT NULL)",
            name="coords_together"),
        CheckConstraint("severity BETWEEN 1 AND 5", name="severity_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    city: Mapped[str] = mapped_column(String(80), nullable=False)
    country: Mapped[str] = mapped_column(String(80), nullable=False)
    lat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    lng: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="Open", index=True)
    # 1 = болмашы ... 5 = қауіпті (адам денсаулығына тікелей қатер)
    severity: Mapped[int] = mapped_column(
        Integer, nullable=False, default=2, server_default="2")
    assigned_volunteer_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("volunteers.id", ondelete="SET NULL"), nullable=True, index=True)
    # Report иесі (resource ownership): өзгертуге/өшіруге тек иесі немесе admin.
    owner_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True)

    volunteer: Mapped[Optional["Volunteer"]] = relationship(back_populates="reports")
    # many-to-many: басқа тұрғындардың растаулары. Report өшсе - растаулары да өшеді.
    confirmations_rel: Mapped[list["ReportConfirmation"]] = relationship(
        back_populates="report", cascade="all, delete-orphan")

    @property
    def confirmations(self) -> int:
        return len(self.confirmations_rel)

    @property
    def priority(self) -> float:
        """Шешілмеген мәселенің маңыздылығы (0 = шешілген). Формула README-де."""
        if self.status == "Resolved":
            return 0.0
        created = self.created_at
        if created.tzinfo is None:  # SQLite timezone сақтамайды
            created = created.replace(tzinfo=timezone.utc)
        age_days = max(0.0, (utcnow() - created).total_seconds() / 86400)
        return round(self.severity * 12 + self.confirmations * 6 + min(age_days, 30) * 1.2, 1)


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("capacity >= 1", name="capacity_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str] = mapped_column(String(80), nullable=False)
    country: Mapped[str] = mapped_column(String(80), nullable=False)
    event_date: Mapped[date] = mapped_column(Date, nullable=False)
    lat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    lng: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=20)

    registrations: Mapped[list["Registration"]] = relationship(
        back_populates="event", cascade="all, delete-orphan")


class Registration(Base):
    """Volunteer <-> Event байланыс кестесі. (event_id, volunteer_id) бірегей."""
    __tablename__ = "registrations"

    event_id: Mapped[int] = mapped_column(
        ForeignKey("events.id", ondelete="CASCADE"), primary_key=True)
    volunteer_id: Mapped[int] = mapped_column(
        ForeignKey("volunteers.id", ondelete="CASCADE"), primary_key=True, index=True)
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow)

    event: Mapped["Event"] = relationship(back_populates="registrations")
    volunteer: Mapped["Volunteer"] = relationship(back_populates="registrations")


class ReportConfirmation(Base):
    """User <-> Report: "мен де осы мәселені көрдім". (report_id, user_id) бірегей,
    сондықтан бір адам бір мәселені тек бір рет растай алады."""
    __tablename__ = "report_confirmations"

    report_id: Mapped[int] = mapped_column(
        ForeignKey("reports.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow)

    report: Mapped["Report"] = relationship(back_populates="confirmations_rel")


# ---------- EcoCoin: кэшбэк, сыйлықтар, күнделікті ойын ----------
class CoinTransaction(Base):
    """EcoCoin журналы (ledger). Баланс = SUM(amount). Әр сыйақы бір рет қана беріледі:
    (user_id, reason, ref_id) бірегей -> бір хабарлама үшін екі рет кэшбэк алу мүмкін емес."""
    __tablename__ = "coin_transactions"
    __table_args__ = (UniqueConstraint("user_id", "reason", "ref_id", name="once_per_ref"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)   # + түсім, - жұмсалды
    reason: Mapped[str] = mapped_column(String(30), nullable=False)
    ref_id: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow)


class Reward(Base):
    """Серіктестердің сыйлықтары (демо). stock = None -> шектеусіз."""
    __tablename__ = "rewards"
    __table_args__ = (CheckConstraint("cost > 0", name="cost_positive"),
                      CheckConstraint("stock IS NULL OR stock >= 0", name="stock_non_negative"))

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    partner: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    cost: Mapped[int] = mapped_column(Integer, nullable=False)
    stock: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class Redemption(Base):
    """Сыйлыққа айырбастау: бірегей промокод беріледі."""
    __tablename__ = "redemptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    reward_id: Mapped[int] = mapped_column(
        ForeignKey("rewards.id", ondelete="RESTRICT"), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    cost: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow)

    reward: Mapped["Reward"] = relationship()


class GameRound(Base):
    """«Қоқысты дұрыс сұрыпта» ойыны: күніне бір раунд (user_id, day бірегей)."""
    __tablename__ = "game_rounds"
    __table_args__ = (UniqueConstraint("user_id", "day", name="one_per_day"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    day: Mapped[date] = mapped_column(Date, nullable=False)
    item_ids: Mapped[str] = mapped_column(String(200), nullable=False)   # "3,7,1,..."
    score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # None = әлі аяқталмаған
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow)
