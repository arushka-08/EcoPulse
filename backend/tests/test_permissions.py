"""Қорғалған endpoint-тер және авторизация (рөл + ownership) тесттері."""
import pytest

from tests.helpers import new_event, rep, vol

PROTECTED = [
    ("post", "/api/reports", {"title": "abc", "description": "12345", "category": "Waste",
                              "city": "Almaty", "country": "KZ"}),
    ("patch", "/api/reports/1", {"title": "New title"}),
    ("delete", "/api/reports/1", None),
    ("post", "/api/reports/1/assign", {"volunteer_id": 1}),
    ("patch", "/api/reports/1/resolve", None),
    ("patch", "/api/reports/1/reopen", None),
    ("get", "/api/volunteers", None),
    ("get", "/api/volunteers/me", None),
    ("get", "/api/volunteers/1", None),
    ("post", "/api/volunteers", {"name": "Aidar", "country": "KZ", "city": "Almaty"}),
    ("patch", "/api/volunteers/1", {"city": "Astana"}),
    ("delete", "/api/volunteers/1", None),
    ("post", "/api/events", {"title": "abc", "description": "12345", "city": "Almaty",
                             "country": "KZ", "event_date": "2030-01-01"}),
    ("patch", "/api/events/1", {"capacity": 5}),
    ("delete", "/api/events/1", None),
    ("get", "/api/events/1/volunteers", None),
    ("post", "/api/events/1/registrations", {"volunteer_id": 1}),
    ("delete", "/api/events/1/registrations/1", None),
    ("get", "/api/users", None),
    ("patch", "/api/users/1/role", {"role": "admin"}),
    ("get", "/auth/me", None),
]


@pytest.mark.parametrize("method,url,body", PROTECTED)
def test_protected_endpoints_without_token_401(client, method, url, body):
    r = getattr(client, method)(url, **({"json": body} if body else {}))
    assert r.status_code == 401, (method, url, r.text)
    assert r.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("method,url,body", PROTECTED[:3])
def test_protected_endpoints_with_invalid_token_401(client, method, url, body):
    h = {"Authorization": "Bearer not.a.token"}
    r = getattr(client, method)(url, headers=h, **({"json": body} if body else {}))
    assert r.status_code == 401


def test_public_endpoints_work_without_token(client):
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/stats").status_code == 200
    assert client.get("/api/reports").status_code == 200
    assert client.get("/api/events").status_code == 200
    assert client.get("/api/events/1").status_code == 200


# ---------- Reports: ownership ----------
def test_report_owner_set_and_owner_can_edit_delete(client, alice):
    r = rep(client, alice).json()
    me = client.get("/auth/me", headers=alice).json()
    assert r["owner_id"] == me["id"]
    ok = client.patch(f"/api/reports/{r['id']}", headers=alice, json={"title": "New title"})
    assert ok.status_code == 200 and ok.json()["title"] == "New title"
    assert client.delete(f"/api/reports/{r['id']}", headers=alice).status_code == 200


def test_other_user_cannot_edit_or_delete_report_403(client, alice, bob):
    rid = rep(client, alice).json()["id"]
    assert client.patch(f"/api/reports/{rid}", headers=bob, json={"title": "Hacked"}).status_code == 403
    assert client.delete(f"/api/reports/{rid}", headers=bob).status_code == 403
    assert client.get(f"/api/reports/{rid}").json()["title"] == "Litter near river"


def test_admin_can_edit_and_delete_any_report(client, alice, admin):
    rid = rep(client, alice).json()["id"]
    assert client.patch(f"/api/reports/{rid}", headers=admin, json={"title": "Moderated"}).status_code == 200
    assert client.delete(f"/api/reports/{rid}", headers=admin).status_code == 200


def test_assign_and_reopen_are_admin_only(client, alice, admin):
    v = vol(client, alice).json()["id"]
    rid = rep(client, alice).json()["id"]
    assert client.post(f"/api/reports/{rid}/assign", headers=alice, json={"volunteer_id": v}).status_code == 403
    assert client.post(f"/api/reports/{rid}/assign", headers=admin, json={"volunteer_id": v}).status_code == 200
    assert client.patch(f"/api/reports/{rid}/resolve", headers=alice).status_code == 200  # тағайындалған волонтер
    assert client.patch(f"/api/reports/{rid}/reopen", headers=alice).status_code == 403
    assert client.patch(f"/api/reports/{rid}/reopen", headers=admin).status_code == 200


def test_resolve_only_admin_or_assigned_volunteer(client, alice, bob, admin):
    v = vol(client, alice).json()["id"]
    rid = rep(client, bob).json()["id"]  # report иесі bob, волонтер alice
    client.post(f"/api/reports/{rid}/assign", headers=admin, json={"volunteer_id": v})
    assert client.patch(f"/api/reports/{rid}/resolve", headers=bob).status_code == 403
    assert client.patch(f"/api/reports/{rid}/resolve", headers=alice).status_code == 200


# ---------- Events: admin only ----------
def test_regular_user_cannot_manage_events_403(client, alice, admin):
    assert new_event(client, alice).status_code == 403
    ev = new_event(client, admin)
    assert ev.status_code == 201
    eid = ev.json()["id"]
    assert client.patch(f"/api/events/{eid}", headers=alice, json={"capacity": 5}).status_code == 403
    assert client.delete(f"/api/events/{eid}", headers=alice).status_code == 403
    assert client.patch(f"/api/events/{eid}", headers=admin, json={"capacity": 5}).status_code == 200
    assert client.delete(f"/api/events/{eid}", headers=admin).status_code == 200


# ---------- Volunteers: ownership ----------
def test_volunteer_profile_belongs_to_user(client, alice):
    r = vol(client, alice)
    assert r.status_code == 201
    me = client.get("/auth/me", headers=alice).json()
    assert r.json()["user_id"] == me["id"] and r.json()["email"] == "alice@example.com"
    assert client.get("/api/volunteers/me", headers=alice).json()["id"] == r.json()["id"]


def test_second_volunteer_profile_409_and_no_profile_404(client, alice, bob):
    assert client.get("/api/volunteers/me", headers=bob).status_code == 404
    assert vol(client, alice).status_code == 201
    assert vol(client, alice).status_code == 409


def test_other_user_cannot_edit_or_delete_volunteer_403(client, alice, bob, admin):
    v = vol(client, alice).json()["id"]
    assert client.patch(f"/api/volunteers/{v}", headers=bob, json={"city": "Astana"}).status_code == 403
    assert client.delete(f"/api/volunteers/{v}", headers=bob).status_code == 403
    assert client.patch(f"/api/volunteers/{v}", headers=alice, json={"city": "Astana"}).status_code == 200
    assert client.delete(f"/api/volunteers/{v}", headers=admin).status_code == 200


# ---------- Event registrations ----------
def test_user_can_register_only_own_profile(client, alice, bob, admin):
    va = vol(client, alice).json()["id"]
    vb = vol(client, bob, name="Bolat").json()["id"]
    assert client.post("/api/events/1/registrations", headers=alice, json={"volunteer_id": va}).status_code == 201
    assert client.post("/api/events/1/registrations", headers=alice, json={"volunteer_id": vb}).status_code == 403
    assert client.post("/api/events/1/registrations", headers=admin, json={"volunteer_id": vb}).status_code == 201


def test_user_cannot_cancel_someone_elses_registration(client, alice, bob, admin):
    va = vol(client, alice).json()["id"]
    client.post("/api/events/1/registrations", headers=alice, json={"volunteer_id": va})
    assert client.delete(f"/api/events/1/registrations/{va}", headers=bob).status_code == 403
    assert client.delete(f"/api/events/1/registrations/{va}", headers=admin).status_code == 200


# ---------- Admin: users ----------
def test_users_list_and_role_change_admin_only(client, alice, admin):
    assert client.get("/api/users", headers=alice).status_code == 403
    users = client.get("/api/users", headers=admin).json()
    assert {u["username"] for u in users} == {"alice", "root"}
    alice_id = next(u["id"] for u in users if u["username"] == "alice")
    assert client.patch(f"/api/users/{alice_id}/role", headers=alice, json={"role": "admin"}).status_code == 403
    r = client.patch(f"/api/users/{alice_id}/role", headers=admin, json={"role": "admin"})
    assert r.status_code == 200 and r.json()["role"] == "admin"
    assert client.patch("/api/users/999/role", headers=admin, json={"role": "user"}).status_code == 404
    assert client.patch("/api/users/999/role", headers=admin, json={"role": "boss"}).status_code == 422


def test_admin_cannot_change_own_role(client, admin):
    me = client.get("/auth/me", headers=admin).json()
    assert client.patch(f"/api/users/{me['id']}/role", headers=admin, json={"role": "user"}).status_code == 409
