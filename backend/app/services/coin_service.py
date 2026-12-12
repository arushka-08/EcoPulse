"""WORKFLOW 8: EcoCoin — экологиялық кэшбэк.

Нақты өмірдегі мәселе: адамдар мәселені байқайды, бірақ хабарламайды ("маған не пайда?").
Шешім: пайдалы әрекет үшін EcoCoin беріледі, оны серіктестердің сыйлықтарына айырбастауға болады.

Алаяқтықтан қорғау (бизнес-ережелер):
  * Хабарлама үшін монета бірден емес — тек оны басқа 2 тұрғын растағанда (VERIFY_THRESHOLD).
    Жалған хабарлама жазып монета алу мүмкін емес.
  * Толық сипаттама (>= 80 таңба) + картадағы нүкте -> қосымша бонус. Адамдар жағдайды
    толық сипаттауға ынталанады.
  * (user_id, reason, ref_id) бірегей -> бір әрекет үшін екі рет төленбейді
    (растап-алып тастап-қайта растау арқылы "фарм" жасау мүмкін емес).
  * Растау үшін монета күніне ең көбі CONFIRM_DAILY_CAP рет.
  * Айырбастау кезінде user жолы құлыпталады (SELECT ... FOR UPDATE) -> екі рет жұмсау болмайды.
"""
import random
import secrets
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models import CoinTransaction, GameRound, Redemption, Report, Reward, User

ALMATY_TZ = timezone(timedelta(hours=5))

EARN = {
    "welcome": 10,          # тіркелгені үшін
    "confirm": 2,           # көршінің хабарламасын растау
    "report_verified": 20,  # хабарламаңызды 2 адам растады
    "detail_bonus": 10,     # толық сипаттама + нүкте
    "report_resolved": 30,  # хабарламаңыз бойынша мәселе шешілді
    "volunteer_fix": 50,    # волонтер ретінде мәселені өзіңіз шештіңіз
    "game_per_answer": 2,   # ойындағы әр дұрыс жауап
}
VERIFY_THRESHOLD = 2
DETAIL_MIN_CHARS = 80
CONFIRM_DAILY_CAP = 10
GAME_ITEMS_PER_ROUND = 8

BINS = ["plastic", "paper", "glass", "organic", "hazardous"]
# id -> дұрыс контейнер. Атаулары мен түсіндірмелері фронтендтегі i18n-де (game_item_<id>)
GAME_ITEMS = {
    1: "plastic",    # пластик бөтелке
    2: "plastic",    # йогурт стақаны
    3: "plastic",    # полиэтилен пакет
    4: "paper",      # газет
    5: "paper",      # картон қорап
    6: "paper",      # жұмыртқа науасы (картон)
    7: "glass",      # шыны банка
    8: "glass",      # шырын бөтелкесі (шыны)
    9: "organic",    # алма қалдығы
    10: "organic",   # банан қабығы
    11: "organic",   # шай / кофе тұнбасы
    12: "hazardous", # батарейка
    13: "hazardous", # энергия үнемдейтін шам
    14: "hazardous", # сынапты термометр
    15: "paper",     # дәптер
    16: "glass",     # әтір шишасы
}


def today() -> date:
    return datetime.now(ALMATY_TZ).date()


# ---------- ledger ----------
def balance(db: Session, user_id: int) -> int:
    return int(db.scalar(select(func.coalesce(func.sum(CoinTransaction.amount), 0))
                         .where(CoinTransaction.user_id == user_id)) or 0)


def award(db: Session, user_id: Optional[int], reason: str, ref_id: int = 0,
          amount: Optional[int] = None) -> int:
    """Монета есептеу (commit жасамайды). Бұрын берілген болса - 0 қайтарады."""
    if user_id is None:
        return 0
    exists = db.scalar(select(CoinTransaction.id).where(
        CoinTransaction.user_id == user_id, CoinTransaction.reason == reason,
        CoinTransaction.ref_id == ref_id))
    if exists:
        return 0
    value = EARN[reason] if amount is None else amount
    db.add(CoinTransaction(user_id=user_id, amount=value, reason=reason, ref_id=ref_id))
    return value


def on_confirmed(db: Session, report: Report, confirmer: User, confirmations: int) -> int:
    """Растаудан кейін: растаушыға +2 (күндік лимитпен), иесіне верификация кэшбэгі."""
    got = 0
    start = datetime.combine(today(), datetime.min.time(), tzinfo=ALMATY_TZ).astimezone(timezone.utc)
    today_confirms = db.scalar(select(func.count()).select_from(CoinTransaction).where(
        CoinTransaction.user_id == confirmer.id, CoinTransaction.reason == "confirm",
        CoinTransaction.created_at >= start)) or 0
    if today_confirms < CONFIRM_DAILY_CAP:
        got = award(db, confirmer.id, "confirm", report.id)
    if confirmations >= VERIFY_THRESHOLD and report.owner_id:
        award(db, report.owner_id, "report_verified", report.id)
        if len(report.description or "") >= DETAIL_MIN_CHARS and report.lat is not None:
            award(db, report.owner_id, "detail_bonus", report.id)
    return got


def on_resolved(db: Session, report: Report, volunteer_user_id: Optional[int]) -> None:
    award(db, report.owner_id, "report_resolved", report.id)
    if volunteer_user_id and volunteer_user_id != report.owner_id:
        award(db, volunteer_user_id, "volunteer_fix", report.id)


def potential_cashback(description: str, has_location: bool) -> dict:
    detailed = len(description or "") >= DETAIL_MIN_CHARS and has_location
    return {"verified": EARN["report_verified"],
            "detail_bonus": EARN["detail_bonus"] if detailed else 0,
            "resolved": EARN["report_resolved"]}


# ---------- әмиян ----------
def wallet(db: Session, user: User) -> dict:
    txs = db.scalars(select(CoinTransaction).where(CoinTransaction.user_id == user.id)
                     .order_by(CoinTransaction.id.desc()).limit(30))
    reds = db.scalars(select(Redemption).where(Redemption.user_id == user.id)
                      .order_by(Redemption.id.desc()))
    rnd = db.scalar(select(GameRound).where(GameRound.user_id == user.id,
                                            GameRound.day == today()))
    earned = int(db.scalar(select(func.coalesce(func.sum(CoinTransaction.amount), 0))
                           .where(CoinTransaction.user_id == user.id,
                                  CoinTransaction.amount > 0)) or 0)
    return {
        "balance": balance(db, user.id), "earned_total": earned,
        "transactions": [{"id": t.id, "amount": t.amount, "reason": t.reason,
                          "ref_id": t.ref_id, "created_at": t.created_at} for t in txs],
        "redemptions": [{"id": r.id, "code": r.code, "cost": r.cost, "created_at": r.created_at,
                         "reward_code": r.reward.code, "reward_title": r.reward.title,
                         "partner": r.reward.partner} for r in reds],
        "game_played_today": bool(rnd and rnd.score is not None),
        "earn_rules": EARN, "verify_threshold": VERIFY_THRESHOLD,
        "detail_min_chars": DETAIL_MIN_CHARS, "confirm_daily_cap": CONFIRM_DAILY_CAP,
    }


# ---------- сыйлықтар ----------
def list_rewards(db: Session, include_inactive: bool = False) -> list[Reward]:
    stmt = select(Reward).order_by(Reward.cost)
    if not include_inactive:
        stmt = stmt.where(Reward.active.is_(True))
    return list(db.scalars(stmt))


def create_reward(db: Session, data) -> Reward:
    if db.scalar(select(Reward.id).where(Reward.code == data.code)):
        raise ConflictError("A reward with this code already exists.")
    reward = Reward(**data.model_dump())
    db.add(reward)
    db.commit()
    db.refresh(reward)
    return reward


def update_reward(db: Session, reward_id: int, data) -> Reward:
    reward = db.get(Reward, reward_id)
    if reward is None:
        raise NotFoundError("Reward not found.")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(reward, k, v)
    db.commit()
    db.refresh(reward)
    return reward


def redeem(db: Session, reward_id: int, user: User) -> Redemption:
    # user жолын құлыптаймыз: бір уақытта екі сұраныс бір монетаны екі рет жұмсай алмайды
    db.scalar(select(User).where(User.id == user.id).with_for_update())
    reward = db.scalar(select(Reward).where(Reward.id == reward_id).with_for_update())
    if reward is None or not reward.active:
        raise NotFoundError("Reward not found.")
    if reward.stock is not None and reward.stock <= 0:
        raise ConflictError("This reward is out of stock.")
    have = balance(db, user.id)
    if have < reward.cost:
        raise BusinessRuleError(
            f"Not enough EcoCoins: you have {have}, this reward costs {reward.cost}.")
    red = Redemption(user_id=user.id, reward_id=reward.id, cost=reward.cost,
                     code="ECO-" + secrets.token_hex(3).upper() + "-" + secrets.token_hex(2).upper())
    db.add(red)
    if reward.stock is not None:
        reward.stock -= 1
    db.flush()                                   # red.id керек
    award(db, user.id, "redeem", red.id, amount=-reward.cost)
    db.commit()
    db.refresh(red)
    return red


# ---------- күнделікті ойын ----------
def _round_out(rnd: GameRound) -> dict:
    return {"round_id": rnd.id, "day": rnd.day, "bins": BINS,
            "items": [int(x) for x in rnd.item_ids.split(",")],
            "finished": rnd.score is not None, "score": rnd.score}


def start_game(db: Session, user: User) -> dict:
    rnd = db.scalar(select(GameRound).where(GameRound.user_id == user.id,
                                            GameRound.day == today()))
    if rnd is None:
        ids = random.sample(sorted(GAME_ITEMS), GAME_ITEMS_PER_ROUND)
        rnd = GameRound(user_id=user.id, day=today(), item_ids=",".join(map(str, ids)))
        db.add(rnd)
        db.commit()
        db.refresh(rnd)
    return _round_out(rnd)


def submit_game(db: Session, user: User, answers: dict[int, str]) -> dict:
    rnd = db.scalar(select(GameRound).where(GameRound.user_id == user.id,
                                            GameRound.day == today()).with_for_update())
    if rnd is None:
        raise NotFoundError("Start today's round first.")
    if rnd.score is not None:
        raise ConflictError("You have already played today. Come back tomorrow!")
    items = [int(x) for x in rnd.item_ids.split(",")]
    if set(answers) != set(items):
        raise BusinessRuleError("Answer every item of today's round exactly once.")
    if any(b not in BINS for b in answers.values()):
        raise BusinessRuleError(f"Unknown bin. Use one of: {', '.join(BINS)}.")
    results = [{"item_id": i, "answer": answers[i], "correct": GAME_ITEMS[i],
                "ok": answers[i] == GAME_ITEMS[i]} for i in items]
    score = sum(r["ok"] for r in results)
    rnd.score = score
    coins = award(db, user.id, "game", rnd.id, amount=score * EARN["game_per_answer"]) if score else 0
    db.commit()
    return {"score": score, "total": len(items), "coins": coins, "results": results,
            "balance": balance(db, user.id)}
