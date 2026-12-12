"""Assignment 8+ жаңартулары: severity, дубликат тексеру, растау, priority,
диспетчер (candidates) және Eco Index аналитикасы."""
from tests.helpers import vol

ALMATY = {"lat": 43.2380, "lng": 76.8890}


def rep_at(client, headers, title="Plastic near river", category="Waste",
           severity=3, lat=ALMATY["lat"], lng=ALMATY["lng"], city="Almaty"):
    return client.post("/api/reports", headers=headers, json={
        "title": title, "description": "Lots of plastic bottles",
        "category": category, "city": city, "country": "Kazakhstan",
        "lat": lat, "lng": lng, "severity": severity})


# ---------- severity ----------
def test_severity_default_and_validation(client, alice):
    r = client.post("/api/reports", headers=alice, json={
        "title": "No severity", "description": "Default value check",
        "category": "Other", "city": "Almaty", "country": "Kazakhstan"})
    assert r.status_code == 201 and r.json()["severity"] == 2
    assert rep_at(client, alice, severity=6).status_code == 422
    assert rep_at(client, alice, severity=0).status_code == 422


def test_owner_can_change_severity(client, alice):
    rid = rep_at(client, alice, severity=2).json()["id"]
    r = client.patch(f"/api/reports/{rid}", headers=alice, json={"severity": 5})
    assert r.status_code == 200 and r.json()["severity"] == 5


# ---------- duplicate detection ----------
def test_duplicate_same_category_nearby_is_rejected(client, alice, bob):
    first = rep_at(client, alice).json()
    # ~30 м қашықтық, санаты бірдей -> 409
    r = rep_at(client, bob, title="Same trash", lat=ALMATY["lat"] + 0.00027)
    assert r.status_code == 409
    assert f"#{first['id']}" in r.json()["detail"]


def test_other_category_or_far_away_is_allowed(client, alice, bob):
    rep_at(client, alice)
    assert rep_at(client, bob, title="Smog", category="Air").status_code == 201
    # ~550 м алыс -> дубликат емес
    assert rep_at(client, bob, title="Other dump",
                  lat=ALMATY["lat"] + 0.005).status_code == 201


def test_resolved_report_does_not_block_new_one(client, alice, admin):
    rid = rep_at(client, alice).json()["id"]
    vid = vol(client, alice).json()["id"]
    client.post(f"/api/reports/{rid}/assign", headers=admin, json={"volunteer_id": vid})
    client.patch(f"/api/reports/{rid}/resolve", headers=admin)
    assert rep_at(client, alice, title="Trash is back").status_code == 201


def test_nearby_endpoint_sorted_by_distance(client, alice):
    rep_at(client, alice, title="Far", category="Air", lat=ALMATY["lat"] + 0.0008)
    rep_at(client, alice, title="Near", category="Water", lat=ALMATY["lat"] + 0.0001)
    r = client.get("/api/reports/nearby", params={**ALMATY, "radius": 200})
    assert r.status_code == 200
    data = r.json()
    assert [x["title"] for x in data] == ["Near", "Far"]
    assert data[0]["distance_m"] < data[1]["distance_m"]
    r = client.get("/api/reports/nearby", params={**ALMATY, "radius": 200,
                                                  "category": "Air"})
    assert [x["title"] for x in r.json()] == ["Far"]


# ---------- confirmations ----------
def test_confirm_flow(client, alice, bob):
    rid = rep_at(client, alice).json()["id"]
    before = client.get(f"/api/reports/{rid}").json()["priority"]

    assert client.post(f"/api/reports/{rid}/confirm").status_code == 401
    assert client.post(f"/api/reports/{rid}/confirm", headers=alice).status_code == 422

    r = client.post(f"/api/reports/{rid}/confirm", headers=bob)
    assert r.status_code == 200 and r.json()["confirmations"] == 1
    assert r.json()["priority"] > before
    assert client.post(f"/api/reports/{rid}/confirm", headers=bob).status_code == 409
    assert client.get("/api/reports/confirmed-by-me", headers=bob).json() == [rid]

    r = client.delete(f"/api/reports/{rid}/confirm", headers=bob)
    assert r.status_code == 200 and r.json()["confirmations"] == 0
    assert client.delete(f"/api/reports/{rid}/confirm", headers=bob).status_code == 404


def test_confirmations_deleted_with_report(client, alice, bob):
    rid = rep_at(client, alice).json()["id"]
    client.post(f"/api/reports/{rid}/confirm", headers=bob)
    assert client.delete(f"/api/reports/{rid}", headers=alice).status_code == 200
    assert client.get("/api/reports/confirmed-by-me", headers=bob).json() == []


# ---------- priority sorting ----------
def test_sort_by_priority(client, alice):
    rep_at(client, alice, title="Minor", category="Other", severity=1)
    rep_at(client, alice, title="Critical", category="Air", severity=5)
    rep_at(client, alice, title="Medium", category="Water", severity=3)
    titles = [r["title"] for r in client.get("/api/reports?sort=priority").json()]
    assert titles == ["Critical", "Medium", "Minor"]
    assert client.get("/api/reports?sort=random").status_code == 422


# ---------- dispatcher ----------
def test_candidates_prefer_skill_and_low_load(client, make_user, admin):
    a, b, c = make_user("vola"), make_user("volb"), make_user("volc")
    client.post("/api/volunteers", headers=a, json={
        "name": "Aru", "country": "Kazakhstan", "city": "Almaty", "skills": "design"})
    client.post("/api/volunteers", headers=b, json={
        "name": "Bek", "country": "Kazakhstan", "city": "Almaty",
        "skills": "River cleanup, recycling"})
    client.post("/api/volunteers", headers=c, json={
        "name": "Cyrus", "country": "Kazakhstan", "city": "Astana",
        "skills": "cleanup"})
    rid = rep_at(client, a).json()["id"]

    r = client.get(f"/api/reports/{rid}/candidates", headers=admin)
    assert r.status_code == 200
    names = [x["name"] for x in r.json()]
    assert names == ["Bek", "Aru"]              # Astana волонтері жоқ, Bek дағдысы сәйкес
    assert r.json()[0]["skill_match"] is True and r.json()[0]["available"] is True
    assert client.get(f"/api/reports/{rid}/candidates", headers=a).status_code == 403


# ---------- insights ----------
def test_insights_empty_db(client):
    r = client.get("/api/stats/insights")
    assert r.status_code == 200
    d = r.json()
    assert d["resolution_rate"] == 0 and d["hotspots"] == [] and d["leaderboard"] == []
    assert 0 <= d["eco_index"] <= 100


def test_insights_counts_hotspots_and_leaderboard(client, alice, bob, admin):
    vid = vol(client, bob, name="Bolat").json()["id"]
    r1 = rep_at(client, alice, severity=5).json()["id"]
    rep_at(client, alice, title="Smog", category="Air", severity=4,
           lat=ALMATY["lat"] + 0.001)
    r3 = rep_at(client, alice, title="Water", category="Water", severity=2,
                lat=ALMATY["lat"] + 0.05).json()["id"]
    client.post(f"/api/reports/{r3}/assign", headers=admin, json={"volunteer_id": vid})
    client.patch(f"/api/reports/{r3}/resolve", headers=bob)

    d = client.get("/api/stats/insights", params={"city": "almaty"}).json()
    assert d["by_category"]["Waste"] == {"total": 1, "open": 1}
    assert d["by_category"]["Water"] == {"total": 1, "open": 0}
    assert d["open_severity_load"] == 9
    assert d["resolution_rate"] == round(1 / 3, 3)
    assert d["avg_resolution_hours"] is not None
    top = d["hotspots"][0]
    assert top["count"] == 2 and top["severity_sum"] == 9 and r1 in top["report_ids"]
    assert d["leaderboard"][0]["name"] == "Bolat" and d["leaderboard"][0]["points"] == 10

    other = client.get("/api/stats/insights", params={"city": "Astana"}).json()
    assert other["by_category"]["Waste"]["total"] == 0


# ---------- жеке үлес ----------
def test_impact_requires_login(client):
    assert client.get("/api/me/impact").status_code == 401


def test_impact_grows_with_actions(client, alice, bob, admin):
    d = client.get("/api/me/impact", headers=bob).json()
    assert d["points"] == 0 and d["level_code"] == "seed" and d["next_level_points"] == 10
    assert not any(b["earned"] for b in d["badges"])

    rid = rep_at(client, alice).json()["id"]
    client.post(f"/api/reports/{rid}/confirm", headers=bob)          # +2
    vid = vol(client, bob, name="Bolat").json()["id"]
    client.post(f"/api/reports/{rid}/assign", headers=admin, json={"volunteer_id": vid})
    client.patch(f"/api/reports/{rid}/resolve", headers=bob)          # +10

    d = client.get("/api/me/impact", headers=bob).json()
    assert d["points"] == 12 and d["level_code"] == "sprout"
    assert d["stats"]["tasks_resolved"] == 1 and d["stats"]["confirmations"] == 1
    earned = {b["code"] for b in d["badges"] if b["earned"]}
    assert earned == {"fixer"}

    a = client.get("/api/me/impact", headers=alice).json()           # 5 + 3 (шешілді)
    assert a["points"] == 8 and {"first_seed", "voice_heard"} <= {b["code"] for b in a["badges"] if b["earned"]}
