"""Тіркелу, логин, JWT және құпиясөз хэштеу тесттері."""
from datetime import timedelta

import pytest

from app.models import User
from app.security import create_access_token, hash_password, verify_password
from tests.conftest import PASSWORD, TestingSession

REG = {"email": "a@example.com", "username": "aidar", "password": PASSWORD}


def test_register_success_and_no_password_leak(client):
    r = client.post("/auth/register", json=REG)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "a@example.com" and body["username"] == "aidar"
    assert body["role"] == "user" and body["is_active"] is True
    assert "password" not in body and "hashed_password" not in body


def test_password_is_stored_hashed(client):
    client.post("/auth/register", json=REG)
    with TestingSession() as db:
        user = db.query(User).one()
        assert user.hashed_password != PASSWORD
        assert user.hashed_password.startswith("$2")  # bcrypt
        assert verify_password(PASSWORD, user.hashed_password)


def test_hash_is_salted():
    assert hash_password(PASSWORD) != hash_password(PASSWORD)


def test_role_in_body_is_ignored(client):
    r = client.post("/auth/register", json={**REG, "role": "admin"})
    assert r.status_code == 201 and r.json()["role"] == "user"


def test_duplicate_email_409(client):
    assert client.post("/auth/register", json=REG).status_code == 201
    r = client.post("/auth/register", json={**REG, "username": "other"})
    assert r.status_code == 409
    r = client.post("/auth/register",
                    json={**REG, "email": "A@Example.com", "username": "other"})
    assert r.status_code == 409  # email регистрге тәуелсіз


def test_duplicate_username_409(client):
    assert client.post("/auth/register", json=REG).status_code == 201
    r = client.post("/auth/register", json={**REG, "email": "b@example.com"})
    assert r.status_code == 409
    r = client.post("/auth/register",
                    json={**REG, "email": "b@example.com", "username": "AIDAR"})
    assert r.status_code == 409


@pytest.mark.parametrize("patch", [
    {"email": "not-an-email"},
    {"username": "ab"},
    {"username": "bad name!"},
    {"password": "short1"},
    {"password": "onlyletters"},
    {"password": "12345678"},
    {"password": "a1" * 40},
])
def test_register_validation_422(client, patch):
    assert client.post("/auth/register", json={**REG, **patch}).status_code == 422


def test_login_success_returns_jwt(client):
    client.post("/auth/register", json=REG)
    r = client.post("/auth/login", data={"username": "aidar", "password": PASSWORD})
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer" and r.json()["access_token"].count(".") == 2


def test_login_with_email(client):
    client.post("/auth/register", json=REG)
    r = client.post("/auth/login", data={"username": "A@example.com", "password": PASSWORD})
    assert r.status_code == 200


def test_login_invalid_credentials_401(client):
    client.post("/auth/register", json=REG)
    wrong = client.post("/auth/login", data={"username": "aidar", "password": "Wrong12345"})
    unknown = client.post("/auth/login", data={"username": "ghost", "password": PASSWORD})
    assert wrong.status_code == 401 and unknown.status_code == 401
    assert wrong.json() == unknown.json()  # бар/жоқ логинді ажыратуға болмайды
    assert wrong.headers["www-authenticate"] == "Bearer"


def test_login_missing_fields_422(client):
    assert client.post("/auth/login", data={"username": "aidar"}).status_code == 422


def test_me_with_and_without_token(client, alice):
    r = client.get("/auth/me", headers=alice)
    assert r.status_code == 200 and r.json()["username"] == "alice"
    assert client.get("/auth/me").status_code == 401


def test_invalid_malformed_and_wrong_scheme_token_401(client, alice):
    assert client.get("/auth/me", headers={"Authorization": "Bearer abc.def.ghi"}).status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer "}).status_code == 401
    token = alice["Authorization"].split()[1]
    assert client.get("/auth/me", headers={"Authorization": f"Basic {token}"}).status_code == 401


def test_tampered_token_401(client, alice):
    token = alice["Authorization"].split()[1]
    bad = token[:-3] + ("AAA" if not token.endswith("AAA") else "BBB")
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {bad}"}).status_code == 401


def test_expired_token_401(client, alice):
    expired = create_access_token(1, expires_delta=timedelta(seconds=-5))
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert r.status_code == 401 and "expired" in r.json()["detail"].lower()


def test_token_of_deleted_user_401(client, alice):
    with TestingSession() as db:
        db.query(User).delete()
        db.commit()
    assert client.get("/auth/me", headers=alice).status_code == 401


def test_inactive_user_403(client, alice):
    with TestingSession() as db:
        db.query(User).update({"is_active": False})
        db.commit()
    assert client.get("/auth/me", headers=alice).status_code == 403
    r = client.post("/auth/login", data={"username": "alice", "password": PASSWORD})
    assert r.status_code == 403


def test_cyrillic_and_kazakh_username_allowed(client):
    """Қазақстан пайдаланушылары үшін: кирилл және қазақ әріптері рұқсат."""
    r = client.post("/auth/register", json={
        "email": "aliya@example.com", "username": "Әлия_2007", "password": "Құпия2026"})
    assert r.status_code == 201, r.text
    assert r.json()["username"] == "әлия_2007"
    r = client.post("/auth/login", data={"username": "ӘЛИЯ_2007", "password": "Құпия2026"})
    assert r.status_code == 200
