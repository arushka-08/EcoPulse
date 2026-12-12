"""Assignment 5/6 бизнес-логикасының тесттері (енді аутентификациямен)."""
from tests.helpers import new_event, rep, vol


def test_validation_422(client, alice):
    assert client.post("/api/volunteers", headers=alice, json={"name": "A"}).status_code == 422
    r = client.post("/api/reports", headers=alice, json={
        "title": "abc", "description": "12345", "category": "Nope",
        "city": "Almaty", "country": "KZ"})
    assert r.status_code == 422


def test_crud_and_404(client, alice, admin):
    v = vol(client, alice).json()["id"]
    assert client.get(f"/api/volunteers/{v}", headers=alice).status_code == 200
    r = client.patch(f"/api/volunteers/{v}", headers=alice, json={"city": "Astana"})
    assert r.status_code == 200 and r.json()["city"] == "Astana"
    assert client.get("/api/volunteers/999", headers=alice).status_code == 404
    assert client.patch("/api/reports/999", headers=alice, json={"title": "xxx"}).status_code == 404
    assert client.delete("/api/events/999", headers=admin).status_code == 404
    rid = rep(client, alice).json()["id"]
    r = client.patch(f"/api/reports/{rid}", headers=alice, json={"title": "New title"})
    assert r.json()["title"] == "New title"
    assert client.delete(f"/api/reports/{rid}", headers=alice).status_code == 200
    assert client.get(f"/api/reports/{rid}").status_code == 404


def test_report_workflow(client, alice, admin):
    v = vol(client, alice).json()["id"]
    r = rep(client, alice).json()["id"]
    assert client.patch(f"/api/reports/{r}/resolve", headers=admin).status_code == 409  # Open
    assert client.post(f"/api/reports/{r}/assign", headers=admin, json={"volunteer_id": v}).status_code == 200
    assert client.post(f"/api/reports/{r}/assign", headers=admin, json={"volunteer_id": v}).status_code == 409
    assert client.get(f"/api/volunteers/{v}", headers=alice).json()["active_reports"] == [r]
    assert client.delete(f"/api/volunteers/{v}", headers=alice).status_code == 409  # active report
    assert client.patch(f"/api/reports/{r}/resolve", headers=admin).json()["status"] == "Resolved"
    assert client.delete(f"/api/volunteers/{v}", headers=alice).status_code == 200
    assert client.get(f"/api/reports/{r}").json()["assigned_volunteer_id"] is None


def test_assign_other_city_422_and_404(client, alice, admin):
    v = vol(client, alice, city="Astana").json()["id"]
    r = rep(client, alice).json()["id"]
    assert client.post(f"/api/reports/{r}/assign", headers=admin, json={"volunteer_id": v}).status_code == 422
    assert client.post(f"/api/reports/{r}/assign", headers=admin, json={"volunteer_id": 999}).status_code == 404


def test_max_three_active_reports(client, alice, admin):
    v = vol(client, alice).json()["id"]
    for _ in range(3):
        rid = rep(client, alice).json()["id"]
        assert client.post(f"/api/reports/{rid}/assign", headers=admin, json={"volunteer_id": v}).status_code == 200
    rid = rep(client, alice).json()["id"]
    assert client.post(f"/api/reports/{rid}/assign", headers=admin, json={"volunteer_id": v}).status_code == 409


def test_event_registration_rules(client, alice, admin):
    v = vol(client, alice).json()["id"]
    url = "/api/events/1/registrations"
    assert client.post(url, headers=alice, json={"volunteer_id": v}).status_code == 201
    assert client.post(url, headers=alice, json={"volunteer_id": v}).status_code == 409
    assert client.post(url, headers=alice, json={"volunteer_id": 999}).status_code == 404
    assert client.get("/api/events/1").json()["registered_count"] == 1
    assert len(client.get("/api/events/1/volunteers", headers=alice).json()) == 1
    assert client.delete("/api/events/1", headers=admin).status_code == 409  # тіркеулер бар
    assert client.delete(f"/api/events/1/registrations/{v}", headers=alice).status_code == 200
    assert client.delete(f"/api/events/1/registrations/{v}", headers=alice).status_code == 404


def test_deleting_volunteer_removes_registrations(client, alice):
    v = vol(client, alice).json()["id"]
    client.post("/api/events/1/registrations", headers=alice, json={"volunteer_id": v})
    assert client.delete(f"/api/volunteers/{v}", headers=alice).status_code == 200
    assert client.get("/api/events/1").json()["registered_count"] == 0


def test_event_full_and_past_date(client, alice, bob, admin):
    ev = new_event(client, admin, capacity=1).json()["id"]
    v1, v2 = vol(client, alice).json()["id"], vol(client, bob, name="Bolat").json()["id"]
    assert client.post(f"/api/events/{ev}/registrations", headers=alice, json={"volunteer_id": v1}).status_code == 201
    assert client.post(f"/api/events/{ev}/registrations", headers=bob, json={"volunteer_id": v2}).status_code == 409
    assert client.patch(f"/api/events/{ev}", headers=admin, json={"capacity": 1}).status_code == 200
    assert new_event(client, admin, date="2020-01-01").status_code == 422


def test_filters_and_stats(client, alice):
    assert len(client.get("/api/events", params={"city": "New York"}).json()) == 1
    assert client.get("/api/reports", params={"status": "Bad"}).status_code == 422
    vol(client, alice)
    rep(client, alice)
    s = client.get("/api/stats").json()
    assert s["volunteers_total"] == 1 and s["reports_by_status"]["Open"] == 1
    assert s["events_total"] == 3
