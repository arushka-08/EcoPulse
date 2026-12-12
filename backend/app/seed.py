"""Бастапқы іс-шаралар (демо деректер). Қайта іске қосса, қайталамайды.

Іске қосу:  python -m app.seed
"""
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config
from app.database import SessionLocal
from app.models import Event, Report, Reward, User
from app.schemas import Role, UserRegister
from app.services import auth_service

SAMPLES = [
    ("Almaty Park Cleanup", "A community cleanup and waste-sorting day.",
     "Almaty", "Kazakhstan", 9, 43.2389, 76.8897, 20),
    ("Tree Planting Weekend", "Plant native trees with local volunteers.",
     "Almaty", "Kazakhstan", 16, 43.2250, 76.9560, 15),
    ("Global Climate Meetup", "Share ideas for a cleaner neighbourhood.",
     "New York", "United States", 23, 40.7128, -74.0060, 50),
]


def seed_events(db: Session) -> int:
    if db.scalar(select(Event.id).limit(1)) is not None:
        return 0
    for title, desc, city, country, days, lat, lng, cap in SAMPLES:
        db.add(Event(title=title, description=desc, city=city, country=country,
                     event_date=date.today() + timedelta(days=days),
                     lat=lat, lng=lng, capacity=cap))
    db.commit()
    return len(SAMPLES)


REPORT_SAMPLES = [
    # title, description, category, city, country, lat, lng, severity, days_ago
    ("Plastic waste near the river", "Bottles and bags along the Esentai riverbank.",
     "Waste", "Almaty", "Kazakhstan", 43.2187, 76.9286, 3, 6),
    ("Smog over the city centre", "Heavy smog in the morning, hard to breathe.",
     "Air", "Almaty", "Kazakhstan", 43.2567, 76.9286, 5, 2),
    ("Broken trees in the park", "Several young trees were damaged after the storm.",
     "Green space", "Almaty", "Kazakhstan", 43.2330, 76.9570, 2, 9),
    ("Illegal dump behind the market", "Construction debris and tyres dumped overnight.",
     "Waste", "Almaty", "Kazakhstan", 43.2655, 76.9450, 4, 4),
    ("Oil film on Sairan lake", "Rainbow film on the water near the south shore.",
     "Water", "Almaty", "Kazakhstan", 43.2390, 76.8705, 4, 1),
    ("Coal smoke from private houses", "Dense black smoke every evening in the district.",
     "Air", "Almaty", "Kazakhstan", 43.2010, 76.8590, 5, 12),
    ("Overflowing bins at the bus stop", "Bins not collected for a week, smell is strong.",
     "Waste", "Almaty", "Kazakhstan", 43.2465, 76.9455, 2, 3),
    ("Sewage leak into Bolshaya Almatinka", "Grey water flowing from a pipe into the river.",
     "Water", "Almaty", "Kazakhstan", 43.2240, 76.8990, 5, 5),
    ("Trees cut for a parking lot", "Mature elms removed without notice.",
     "Green space", "Almaty", "Kazakhstan", 43.2550, 76.9120, 3, 7),
    ("Burning leaves in the yard", "Neighbours burn fallen leaves every weekend.",
     "Air", "Almaty", "Kazakhstan", 43.2160, 76.9330, 2, 1),
]


def seed_reports(db: Session) -> int:
    """Карта бос болмас үшін демо хабарламалар (кесте бос болса ғана)."""
    if db.scalar(select(Report.id).limit(1)) is not None:
        return 0
    now = datetime.now(timezone.utc)
    for title, desc, cat, city, country, lat, lng, sev, ago in REPORT_SAMPLES:
        db.add(Report(title=title, description=desc, category=cat, city=city,
                      country=country, lat=lat, lng=lng, status="Open",
                      severity=sev, created_at=now - timedelta(days=ago)))
    db.commit()
    return len(REPORT_SAMPLES)


REWARD_SAMPLES = [
    # code, title, partner, description, cost, stock
    ("eco_lecture", "Ticket to an eco lecture", "EcoPulse community",
     "A free seat at the monthly open lecture about urban ecology.", 40, None),
    ("coffee_own_cup", "Coffee in your own cup", "Partner café (demo)",
     "One filter coffee when you bring a reusable cup.", 60, 50),
    ("bike_30", "30-minute city bike ride", "Bike sharing partner (demo)",
     "One 30-minute ride on a shared city bike.", 80, 100),
    ("eco_bag", "Reusable shopping bag", "EcoPulse community",
     "A strong canvas bag made from recycled cotton.", 120, 30),
    ("plant_tree", "A tree planted in your name", "Tree planting volunteers",
     "Volunteers plant a tree at the next planting weekend and tag it with your name.", 200, None),
]


def seed_rewards(db: Session) -> int:
    """Сыйлықтар дүкені бос болмас үшін (кесте бос болса ғана)."""
    if db.scalar(select(Reward.id).limit(1)) is not None:
        return 0
    for code, title, partner, desc, cost, stock in REWARD_SAMPLES:
        db.add(Reward(code=code, title=title, partner=partner, description=desc,
                      cost=cost, stock=stock, active=True))
    db.commit()
    return len(REWARD_SAMPLES)


def seed_admin(db: Session) -> bool:
    """ADMIN_EMAIL / ADMIN_USERNAME / ADMIN_PASSWORD (.env) бойынша бастапқы админ жасайды.
    Құпиясөз кодта жазылмайды; айнымалылар берілмесе өткізіп жібереді."""
    if not config.ADMIN_EMAIL or not config.ADMIN_PASSWORD:
        print("ADMIN_EMAIL / ADMIN_PASSWORD are not set - admin was not created.")
        return False
    exists = db.scalar(select(User.id).where(
        (User.email == config.ADMIN_EMAIL.lower())
        | (User.username == config.ADMIN_USERNAME.lower())))
    if exists:
        return False
    auth_service.register_user(
        db, UserRegister(email=config.ADMIN_EMAIL, username=config.ADMIN_USERNAME,
                         password=config.ADMIN_PASSWORD), role=Role.admin)
    return True


if __name__ == "__main__":
    with SessionLocal() as session:
        print(f"Seeded {seed_events(session)} events.")
        print(f"Seeded {seed_reports(session)} reports.")
        print(f"Seeded {seed_rewards(session)} rewards.")
        print("Admin created." if seed_admin(session) else "Admin: nothing to do.")
