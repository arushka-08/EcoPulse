"""Ортақ тест баптауы: SQLite in-memory, JWT тест кілті, user/admin helper-лері."""
import os

# app импортталмай тұрып орнатылуы керек (config.py оқиды)
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only-0123456789abcdef"
os.environ["BCRYPT_ROUNDS"] = "4"  # тесттер жылдам болу үшін

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, event  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.database import Base, get_db  # noqa: E402
from app.models import User  # noqa: E402
from app.seed import seed_events  # noqa: E402
from main import app  # noqa: E402

engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                       poolclass=StaticPool)


@event.listens_for(engine, "connect")
def _fk_on(dbapi_conn, _):
    dbapi_conn.execute("PRAGMA foreign_keys=ON")


TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
PASSWORD = "Passw0rd123"


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestingSession() as db:
        seed_events(db)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def make_user(client):
    """make_user("alice") -> Authorization headers. admin=True -> рөлі admin болады."""
    def _make(username, admin=False):
        email = f"{username}@example.com"
        r = client.post("/auth/register", json={
            "email": email, "username": username, "password": PASSWORD})
        assert r.status_code == 201, r.text
        if admin:
            with TestingSession() as db:
                db.query(User).filter(User.username == username).update({"role": "admin"})
                db.commit()
        r = client.post("/auth/login", data={"username": username, "password": PASSWORD})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['access_token']}"}
    return _make


@pytest.fixture
def alice(make_user):
    return make_user("alice")


@pytest.fixture
def bob(make_user):
    return make_user("bob")


@pytest.fixture
def admin(make_user):
    return make_user("root", admin=True)
