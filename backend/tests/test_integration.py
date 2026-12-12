"""Assignment 8: фронтенд интеграциясы және деплойға қатысты тесттер."""
from app.config import normalize_database_url
from tests.helpers import vol


def test_database_url_normalized_for_hosting_providers():
    assert normalize_database_url("postgres://u:p@h:5432/db") == \
        "postgresql+psycopg2://u:p@h:5432/db"
    assert normalize_database_url("postgresql://u:p@h/db?sslmode=require") == \
        "postgresql+psycopg2://u:p@h/db?sslmode=require"
    assert normalize_database_url("postgresql+psycopg2://u:p@h/db") == \
        "postgresql+psycopg2://u:p@h/db"
    assert normalize_database_url("sqlite://") == "sqlite://"


def test_cors_preflight_allows_frontend_origin(client):
    r = client.options("/api/reports", headers={
        "Origin": "http://localhost:5500",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type"})
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:5500"
    assert "authorization" in r.headers["access-control-allow-headers"].lower()


def test_cors_rejects_unknown_origin(client):
    r = client.get("/api/stats", headers={"Origin": "https://evil.example.com"})
    assert "access-control-allow-origin" not in r.headers


def test_every_response_has_request_id(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["database"] == "connected"
    assert r.headers.get("x-request-id")


def test_frontend_is_served(client):
    r = client.get("/")
    assert r.status_code == 200 and "EcoPulse" in r.text
    for f in ("config.js", "api.js", "app.js", "auth.js", "i18n.js", "style.css"):
        assert client.get(f"/{f}").status_code == 200, f


def test_volunteer_detail_has_owner_for_frontend(client, alice):
    v = vol(client, alice).json()
    detail = client.get(f"/api/volunteers/{v['id']}", headers=alice).json()
    assert detail["user_id"] == v["user_id"]
    assert detail["events"] == [] and detail["active_reports"] == []


def test_frontend_flow_register_login_report_owner(client):
    """Фронтенд жасайтын сұраныстар тізбегі: register(JSON) -> login(form) -> me -> report."""
    r = client.post("/auth/register", json={
        "email": "flow@example.com", "username": "flow", "password": "Passw0rd123"})
    assert r.status_code == 201
    tok = client.post("/auth/login", data={"username": "flow@example.com",
                                           "password": "Passw0rd123"}).json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}
    me = client.get("/auth/me", headers=h).json()
    rep = client.post("/api/reports", headers=h, json={
        "title": "Trash", "description": "Plastic bags", "category": "Waste",
        "city": "Almaty", "country": "Kazakhstan", "lat": 43.2, "lng": 76.9})
    assert rep.status_code == 201 and rep.json()["owner_id"] == me["id"]
    assert client.get("/auth/me", headers={"Authorization": "Bearer bad"}).status_code == 401
