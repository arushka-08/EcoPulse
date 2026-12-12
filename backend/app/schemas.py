"""Pydantic схемалары: сұраныс валидациясы мен жауап форматы."""
from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import (BaseModel, ConfigDict, EmailStr, Field, field_validator,
                      model_validator)


# ---------- Enums ----------
class Category(str, Enum):
    waste = "Waste"
    air = "Air"
    water = "Water"
    green = "Green space"
    other = "Other"


class ReportStatus(str, Enum):
    open = "Open"
    in_progress = "In Progress"
    resolved = "Resolved"


class Role(str, Enum):
    user = "user"
    admin = "admin"


# ---------- Auth / Users ----------
class UserRegister(BaseModel):
    """Тіркелу деректері. Рөл клиенттен алынбайды (әрқашан 'user')."""
    email: EmailStr
    username: str = Field(min_length=3, max_length=30,
                          pattern=r"^\w+$",
                          description="Letters (Latin, Cyrillic, Kazakh), digits and underscore")
    password: str = Field(min_length=8, max_length=72)

    @field_validator("username")
    @classmethod
    def lower_username(cls, v: str) -> str:
        return v.lower()

    @field_validator("password")
    @classmethod
    def strong_password(cls, v: str) -> str:
        if len(v.encode("utf-8")) > 72:  # bcrypt шегі: 72 байт
            raise ValueError("Password must be at most 72 bytes long")
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one letter and one digit")
        return v


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    username: str
    role: Role
    is_active: bool
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RoleUpdate(BaseModel):
    role: Role


# ---------- Volunteers ----------
class VolunteerCreate(BaseModel):
    """Email аккаунттан алынады (user.email), сондықтан бұл жерде жоқ."""
    name: str = Field(min_length=2, max_length=80)
    country: str = Field(min_length=2, max_length=80)
    city: str = Field(min_length=2, max_length=80)
    skills: str = Field(default="", max_length=300)


class VolunteerUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    country: Optional[str] = Field(default=None, min_length=2, max_length=80)
    city: Optional[str] = Field(default=None, min_length=2, max_length=80)
    skills: Optional[str] = Field(default=None, max_length=300)


class VolunteerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    country: str
    city: str
    skills: str
    user_id: Optional[int] = None
    created_at: datetime


class VolunteerDetail(VolunteerOut):
    active_reports: list[int]
    events: list[int]


# ---------- Reports ----------
class ReportCreate(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=5, max_length=1000)
    category: Category
    city: str = Field(min_length=2, max_length=80)
    country: str = Field(min_length=2, max_length=80)
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lng: Optional[float] = Field(default=None, ge=-180, le=180)
    severity: int = Field(default=2, ge=1, le=5,
                          description="1 = minor ... 5 = dangerous to health")

    @model_validator(mode="after")
    def coords_together(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError("lat and lng must be provided together")
        return self


class ReportUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=120)
    description: Optional[str] = Field(default=None, min_length=5, max_length=1000)
    category: Optional[Category] = None
    severity: Optional[int] = Field(default=None, ge=1, le=5)


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    category: Category
    city: str
    country: str
    lat: Optional[float]
    lng: Optional[float]
    status: ReportStatus
    assigned_volunteer_id: Optional[int]
    owner_id: Optional[int] = None
    created_at: datetime
    resolved_at: Optional[datetime]
    severity: int = 2
    confirmations: int = 0
    priority: float = 0


class NearbyReport(ReportOut):
    distance_m: int


class CandidateOut(BaseModel):
    """Тағайындауға үміткер волонтер: жүктемесі және дағдысы сәйкес келе ме."""
    id: int
    name: str
    city: str
    skills: str
    active_reports: int
    resolved_reports: int
    skill_match: bool
    available: bool


class AssignRequest(BaseModel):
    volunteer_id: int = Field(gt=0)


# ---------- Events ----------
class EventCreate(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=5, max_length=1000)
    city: str = Field(min_length=2, max_length=80)
    country: str = Field(min_length=2, max_length=80)
    event_date: date
    capacity: int = Field(default=20, ge=1, le=500)
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lng: Optional[float] = Field(default=None, ge=-180, le=180)


class EventUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=120)
    description: Optional[str] = Field(default=None, min_length=5, max_length=1000)
    event_date: Optional[date] = None
    capacity: Optional[int] = Field(default=None, ge=1, le=500)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    city: str
    country: str
    event_date: date
    lat: Optional[float]
    lng: Optional[float]
    capacity: int
    registered_count: int
    spots_left: int


class RegistrationRequest(BaseModel):
    volunteer_id: int = Field(gt=0)


class RegistrationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_id: int
    volunteer_id: int
    registered_at: datetime
    message: str


class CategoryStat(BaseModel):
    total: int
    open: int


class Hotspot(BaseModel):
    lat: float
    lng: float
    count: int
    open: int
    severity_sum: int
    top_category: str
    report_ids: list[int]


class LeaderRow(BaseModel):
    volunteer_id: int
    name: str
    city: str
    resolved: int
    events: int
    active: int
    points: int


class InsightsOut(BaseModel):
    city: Optional[str]
    eco_index: int
    resolution_rate: float
    avg_resolution_hours: Optional[float]
    open_severity_load: int
    by_category: dict[str, CategoryStat]
    by_severity: dict[str, int]
    hotspots: list[Hotspot]
    leaderboard: list[LeaderRow]


class StatsOut(BaseModel):
    reports_total: int
    reports_by_status: dict[str, int]
    volunteers_total: int
    events_total: int
    registrations_total: int


# ---------- Жеке үлес ("Менің бағым") ----------
class ImpactStats(BaseModel):
    reports: int
    own_resolved: int
    confirmations: int
    tasks_resolved: int
    events: int
    is_volunteer: bool


class Badge(BaseModel):
    code: str
    value: int
    target: int
    earned: bool


class ImpactOut(BaseModel):
    points: int
    level: int
    level_code: str
    next_level_points: Optional[int]
    level_progress: float
    stats: ImpactStats
    badges: list[Badge]


# ---------- EcoCoin: әмиян, сыйлықтар, ойын ----------
class CoinTx(BaseModel):
    id: int
    amount: int
    reason: str
    ref_id: int
    created_at: datetime


class RedemptionOut(BaseModel):
    id: int
    code: str
    cost: int
    created_at: datetime
    reward_code: str
    reward_title: str
    partner: str


class WalletOut(BaseModel):
    balance: int
    earned_total: int
    transactions: list[CoinTx]
    redemptions: list[RedemptionOut]
    game_played_today: bool
    earn_rules: dict[str, int]
    verify_threshold: int
    detail_min_chars: int
    confirm_daily_cap: int


class RewardBase(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    partner: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=1000)
    cost: int = Field(gt=0, le=100_000)
    stock: Optional[int] = Field(default=None, ge=0)
    active: bool = True


class RewardCreate(RewardBase):
    code: str = Field(min_length=3, max_length=40, pattern=r"^[a-z0-9_]+$")


class RewardUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=120)
    cost: Optional[int] = Field(default=None, gt=0, le=100_000)
    stock: Optional[int] = Field(default=None, ge=0)
    active: Optional[bool] = None


class RewardOut(RewardBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str


class RedeemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    cost: int
    reward_id: int
    created_at: datetime


class GameRoundOut(BaseModel):
    round_id: int
    day: date
    bins: list[str]
    items: list[int]
    finished: bool
    score: Optional[int]


class GameSubmit(BaseModel):
    answers: dict[int, str] = Field(min_length=1, max_length=20)


class GameResultItem(BaseModel):
    item_id: int
    answer: str
    correct: str
    ok: bool


class GameResult(BaseModel):
    score: int
    total: int
    coins: int
    results: list[GameResultItem]
    balance: int
