"""EcoCoin кэшбэк, сыйлықтар дүкені және күнделікті сұрыптау ойыны."""
from app.services.coin_service import GAME_ITEMS
from tests.helpers import vol

LONG = ("A big pile of plastic bottles and bags on the riverbank next to the footbridge, "
        "about two metres wide, it has been there for a week.")


def wallet(client, h):
    r = client.get("/api/wallet", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def report(client, h, description=LONG, lat=43.2380, lng=76.8890, category="Waste"):
    r = client.post("/api/reports", headers=h, json={
        "title": "Plastic on the riverbank", "description": description,
        "category": category, "city": "Almaty", "country": "Kazakhstan",
        "lat": lat, "lng": lng, "severity": 3})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def reasons(w):
    return sorted(t["reason"] for t in w["transactions"])


# ---------- әмиян ----------
def test_wallet_requires_login(client):
    assert client.get("/api/wallet").status_code == 401


def test_welcome_bonus(client, alice):
    w = wallet(client, alice)
    assert w["balance"] == 10 and reasons(w) == ["welcome"]
    assert w["earn_rules"]["report_verified"] == 20 and w["verify_threshold"] == 2


# ---------- кэшбэк: тек расталғаннан кейін ----------
def test_cashback_only_after_two_confirmations(client, alice, bob, make_user):
    rid = report(client, alice)
    assert wallet(client, alice)["balance"] == 10           # жазғаны үшін бірден ештеңе жоқ

    client.post(f"/api/reports/{rid}/confirm", headers=bob)
    assert wallet(client, bob)["balance"] == 12             # растаушыға +2
    assert wallet(client, alice)["balance"] == 10           # әзірге 1 растау

    carol = make_user("carol")
    client.post(f"/api/reports/{rid}/confirm", headers=carol)
    w = wallet(client, alice)
    assert w["balance"] == 10 + 20 + 10                     # verified + толық сипаттама бонусы
    assert reasons(w) == ["detail_bonus", "report_verified", "welcome"]


def test_no_farming_by_unconfirm_reconfirm(client, alice, bob):
    rid = report(client, alice)
    for _ in range(3):
        client.post(f"/api/reports/{rid}/confirm", headers=bob)
        client.delete(f"/api/reports/{rid}/confirm", headers=bob)
    assert wallet(client, bob)["balance"] == 12             # +2 тек бір рет


def test_short_description_gets_no_detail_bonus(client, alice, bob, make_user):
    rid = report(client, alice, description="Rubbish here")
    client.post(f"/api/reports/{rid}/confirm", headers=bob)
    client.post(f"/api/reports/{rid}/confirm", headers=make_user("carol"))
    assert reasons(wallet(client, alice)) == ["report_verified", "welcome"]


def test_resolve_pays_owner_and_volunteer_once(client, alice, bob, admin):
    rid = report(client, alice)
    vid = vol(client, bob, name="Bolat").json()["id"]
    client.post(f"/api/reports/{rid}/assign", headers=admin, json={"volunteer_id": vid})
    assert client.patch(f"/api/reports/{rid}/resolve", headers=bob).status_code == 200
    assert wallet(client, alice)["balance"] == 10 + 30
    assert wallet(client, bob)["balance"] == 10 + 50
    # қайта ашып, қайта шешсе - екінші рет төленбейді
    client.patch(f"/api/reports/{rid}/reopen", headers=admin)
    client.post(f"/api/reports/{rid}/assign", headers=admin, json={"volunteer_id": vid})
    client.patch(f"/api/reports/{rid}/resolve", headers=bob)
    assert wallet(client, alice)["balance"] == 40 and wallet(client, bob)["balance"] == 60


# ---------- сыйлықтар ----------
def test_reward_admin_only(client, alice, admin):
    body = {"code": "test_gift", "title": "Test gift", "partner": "Demo", "cost": 10, "stock": 1}
    assert client.post("/api/rewards", headers=alice, json=body).status_code == 403
    assert client.post("/api/rewards", headers=admin, json=body).status_code == 201
    assert client.post("/api/rewards", headers=admin, json=body).status_code == 409
    assert [r["code"] for r in client.get("/api/rewards").json()] == ["test_gift"]


def test_redeem_flow(client, alice, bob, admin):
    cheap = client.post("/api/rewards", headers=admin, json={
        "code": "sticker", "title": "Eco sticker", "partner": "Demo", "cost": 10, "stock": 1}).json()
    pricey = client.post("/api/rewards", headers=admin, json={
        "code": "bike", "title": "Bike ride", "partner": "Demo", "cost": 80}).json()

    r = client.post(f"/api/rewards/{pricey['id']}/redeem", headers=alice)
    assert r.status_code == 422 and "Not enough" in r.json()["detail"]

    r = client.post(f"/api/rewards/{cheap['id']}/redeem", headers=alice)
    assert r.status_code == 201 and r.json()["code"].startswith("ECO-")
    w = wallet(client, alice)
    assert w["balance"] == 0 and w["redemptions"][0]["reward_code"] == "sticker"

    # қойма бітті
    assert client.post(f"/api/rewards/{cheap['id']}/redeem", headers=bob).status_code == 409
    assert client.post("/api/rewards/999/redeem", headers=bob).status_code == 404
    assert client.post(f"/api/rewards/{cheap['id']}/redeem").status_code == 401


# ---------- ойын ----------
def test_game_round_once_per_day(client, alice):
    r1 = client.post("/api/game/start", headers=alice).json()
    r2 = client.post("/api/game/start", headers=alice).json()
    assert len(r1["items"]) == 8 and r1 == r2 and r1["finished"] is False
    assert "correct" not in str(r1)                         # дұрыс жауаптар жасырын

    bad = {str(i): "plastic" for i in r1["items"][:-1]}     # бір зат жетпейді
    assert client.post("/api/game/submit", headers=alice, json={"answers": bad}).status_code == 422
    wrong_bin = {str(i): "metal" for i in r1["items"]}
    assert client.post("/api/game/submit", headers=alice, json={"answers": wrong_bin}).status_code == 422

    answers = {str(i): GAME_ITEMS[i] for i in r1["items"]}
    first = r1["items"][0]
    answers[str(first)] = "paper" if GAME_ITEMS[first] != "paper" else "glass"   # 1 қате
    res = client.post("/api/game/submit", headers=alice, json={"answers": answers}).json()
    assert res["score"] == 7 and res["coins"] == 14 and res["balance"] == 24
    assert [x["ok"] for x in res["results"]].count(False) == 1

    assert client.post("/api/game/submit", headers=alice, json={"answers": answers}).status_code == 409
    assert client.post("/api/game/start", headers=alice).json()["finished"] is True
    assert wallet(client, alice)["game_played_today"] is True


def test_game_requires_login(client):
    assert client.post("/api/game/start").status_code == 401
