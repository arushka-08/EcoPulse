# Фронтендтің E2E тесті (Playwright). Іске қосу: README-дегі "QA" бөлімін қараңыз.
import sys, time
from playwright.sync_api import sync_playwright

# MapLibre (WebGL) headless браузерде/CDN-сіз жүктелмейді -> map3d.js шақыратын API-дің жалған нұсқасы
MAPLIBRE_STUB = """
window.__map = {sources:{}, layers:{}, calls:[]};
class Ev{constructor(){this.h={}} on(n,a,b){(this.h[n]=this.h[n]||[]).push(b||a);return this} fire(n,e){(this.h[n]||[]).forEach(f=>f(e))}}
window.maplibregl={supported:()=>true,
 Map:class extends Ev{constructor(o){super();this.b=o.bearing||0;setTimeout(()=>this.fire('load'),30)}
  getStyle(){return {layers:[{id:'label',type:'symbol'}]}} addControl(){} addSource(id){__map.sources[id]={setData:d=>{__map.sources[id].data=d}}}
  addLayer(l){__map.layers[l.id]=l} getSource(id){return __map.sources[id]} getLayer(id){return __map.layers[id]}
  setLayoutProperty(id,k,v){__map.layers[id].vis=v} getCanvas(){return {style:{}}} getBearing(){return this.b} setBearing(b){this.b=b}
  flyTo(o){__map.calls.push(['flyTo',o])} easeTo(o){__map.calls.push(['easeTo',o])} queryRenderedFeatures(){return []} resize(){}},
 NavigationControl:class{},
 Popup:class{setLngLat(){return this} setHTML(){return this} addTo(){return this} remove(){}},
 Marker:class{constructor(o){this.el=(o&&o.element)||document.createElement('div')} setLngLat(){return this} setPopup(){return this} addTo(){return this} remove(){} getElement(){return this.el}}};
"""
errors = []
def step(name): print("--", name)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and errors.append("console: " + m.text))
    pg.route("**/unpkg.com/**", lambda r: r.fulfill(body=MAPLIBRE_STUB if r.request.url.endswith(".js") else "", content_type="application/javascript" if r.request.url.endswith(".js") else "text/css"))
    pg.route("**/fonts.googleapis.com/**", lambda r: r.fulfill(body="", content_type="text/css"))
    pg.on("dialog", lambda d: d.accept())  # confirm()
    pg.goto("http://localhost:5500/?debug=1"); pg.wait_for_timeout(800)

    step("public data from API on other origin")
    assert pg.text_content("#reportCount") == "1", pg.text_content("#reportCount")
    assert "Seed report" in pg.text_content("#reportList")
    assert "Almaty Park Cleanup" in pg.text_content("#eventGrid")
    assert pg.is_visible("#reportLoginNote")
    assert not pg.is_visible("#admin")

    step("anonymous submit -> login dialog")
    pg.fill("#reportForm [name=title]", "Trash at lake"); pg.fill("#reportForm [name=description]", "Lots of trash")
    pg.click("#reportForm [type=submit]"); pg.wait_for_timeout(200)
    assert pg.is_visible("#authDialog")

    step("signup validation + server 409")
    pg.click("#authSwitch")
    pg.fill("#authForm [name=email]", "admin@x.com"); pg.fill("#authForm [name=username]", "alice"); pg.fill("#authForm [name=password]", "short")
    pg.click("#authSubmit"); assert "8" in pg.text_content("#authMsg"), pg.text_content("#authMsg")
    pg.fill("#authForm [name=password]", "Passw0rd123"); pg.click("#authSubmit"); pg.wait_for_timeout(300)
    assert "already registered" in pg.text_content("#authMsg"), pg.text_content("#authMsg")
    pg.fill("#authForm [name=email]", "alice@x.com"); pg.click("#authSubmit"); pg.wait_for_timeout(600)
    assert not pg.is_visible("#authDialog"); assert "alice" in pg.text_content("#authBox")

    step("create report as alice")
    pg.fill("#reportForm [name=title]", "Trash at lake"); pg.fill("#reportForm [name=description]", "Lots of trash")
    pg.click("#reportForm [type=submit]"); pg.wait_for_timeout(500)
    assert "Thanks" in pg.text_content("#reportMsg"); assert pg.text_content("#reportCount") == "2"
    card = pg.locator(".report-card", has_text="Trash at lake")
    assert card.locator("[data-act=edit]").count() == 1
    assert pg.locator(".report-card", has_text="Seed report").locator("[data-act=edit]").count() == 0

    step("edit report")
    card.locator("[data-act=edit]").click(); pg.fill("#modal [name=title]", "Trash at the lake"); pg.click("#modalOk"); pg.wait_for_timeout(400)
    assert "Trash at the lake" in pg.text_content("#reportList")

    step("join event without profile -> hint; create profile; join; leave")
    pg.locator("#eventGrid [data-act=join]").first.click(); pg.wait_for_timeout(200)
    assert "profile" in pg.text_content("#toast").lower()
    pg.fill("#volunteerForm [name=name]", "Alice A"); pg.fill("#volunteerForm [name=city]", "Almaty"); pg.fill("#volunteerForm [name=country]", "Kazakhstan")
    pg.click("#volunteerForm [type=submit]"); pg.wait_for_timeout(500)
    assert pg.is_visible("#profileCard") and "Alice A" in pg.text_content("#profileCard")
    pg.locator("#eventGrid [data-act=join]").first.click(); pg.wait_for_timeout(500)
    assert pg.locator("#eventGrid [data-act=leave]").count() == 1
    assert "Almaty Park Cleanup" in pg.text_content("#profileCard")
    pg.locator("#eventGrid [data-act=leave]").first.click(); pg.wait_for_timeout(500)
    assert pg.locator("#eventGrid [data-act=leave]").count() == 0
    pg.locator("#eventGrid [data-act=join]").first.click(); pg.wait_for_timeout(500)

    step("logout -> login as admin")
    pg.click("#logoutBtn"); pg.wait_for_timeout(400)
    assert pg.locator("#reportList [data-act=edit]").count() == 0
    pg.click("#loginBtn"); pg.fill("#authForm [name=username]", "admin"); pg.fill("#authForm [name=password]", "wrongpass1")
    pg.click("#authSubmit"); pg.wait_for_timeout(300); assert "Incorrect" in pg.text_content("#authMsg")
    pg.fill("#authForm [name=password]", "Admin12345"); pg.click("#authSubmit"); pg.wait_for_timeout(700)
    assert pg.is_visible("#admin") and "alice" in pg.text_content("#userRows")

    step("admin assigns alice's report")
    pg.locator(".report-card", has_text="Trash at the lake").locator("[data-act=assign]").click(); pg.wait_for_timeout(300)
    assert "Alice A" in pg.text_content("#modalBody"), pg.text_content("#modalBody")
    assert pg.locator("#modalBody input[name=volunteer_id]:checked").count() == 1   # үздік үміткер алдын ала таңдалған
    pg.click("#modalOk"); pg.wait_for_timeout(500)
    c = pg.locator(".report-card", has_text="Trash at the lake")
    assert "In progress" in c.text_content() and "Alice A" in c.text_content()

    step("crowd confirmation: admin confirms seed report -> priority grows, cannot confirm twice")
    seed = pg.locator(".report-card", has_text="Seed report")
    p0 = int(seed.locator(".prio b").text_content())
    seed.locator("[data-act=confirm]").click(); pg.wait_for_timeout(500)
    seed = pg.locator(".report-card", has_text="Seed report")
    assert seed.locator("[data-act=unconfirm]").count() == 1 and seed.locator(".conf b").text_content() == "1"
    assert int(seed.locator(".prio b").text_content()) > p0
    seed.locator("[data-act=unconfirm]").click(); pg.wait_for_timeout(500)
    assert pg.locator(".report-card", has_text="Seed report").locator(".conf b").text_content() == "0"

    step("admin: participants, create event, delete blocked (409)")
    pg.locator("#eventGrid [data-act=people]").first.click(); pg.wait_for_timeout(300)
    assert "Alice A" in pg.text_content("#modalBody"); pg.click("#modalCancel")
    pg.click("#eventCreate summary"); pg.fill("#eventForm [name=title]", "River day"); pg.fill("#eventForm [name=event_date]", "2031-05-05"); pg.fill("#eventForm [name=description]", "Clean the river")
    pg.click("#eventForm [type=submit]"); pg.wait_for_timeout(500); assert "River day" in pg.text_content("#eventGrid")
    pg.locator(".event-card", has_text="Almaty Park Cleanup").locator("[data-act=delete]").click(); pg.wait_for_timeout(400)
    assert "registered volunteers" in pg.text_content("#toast"), pg.text_content("#toast")

    step("admin role change")
    pg.select_option("#userRows select[data-user='2']", "admin"); pg.wait_for_timeout(300)
    assert "Role updated" in pg.text_content("#toast")

    step("alice resolves assigned report (as admin now, also fine) via role->user")
    pg.select_option("#userRows select[data-user='2']", "user"); pg.wait_for_timeout(300)
    pg.click("#logoutBtn"); pg.wait_for_timeout(300)
    pg.click("#loginBtn"); pg.fill("#authForm [name=username]", "alice"); pg.fill("#authForm [name=password]", "Passw0rd123"); pg.click("#authSubmit"); pg.wait_for_timeout(700)
    c = pg.locator(".report-card", has_text="Trash at the lake")
    assert c.locator("[data-act=resolve]").count() == 1; assert c.locator("[data-act=delete]").count() == 0
    c.locator("[data-act=resolve]").click(); pg.wait_for_timeout(500)
    assert "Resolved" in pg.locator(".report-card", has_text="Trash at the lake").text_content()

    step("own report cannot be confirmed; duplicate detection near seed report (409)")
    assert pg.locator(".report-card", has_text="Trash at the lake").locator("[data-act=confirm]").count() == 0
    pg.evaluate("setReportLocation(43.2201, 76.9301)")          # ~15 м, санаты Waste
    pg.wait_for_timeout(500)
    assert pg.is_visible("#dupBox") and "Seed report" in pg.text_content("#dupBox"), pg.text_content("#dupBox")
    assert pg.evaluate("window.__map.sources['reports'].data.features.length") >= 1
    pg.fill("#reportForm [name=title]", "Same trash"); pg.fill("#reportForm [name=description]", "Same pile of trash")
    pg.click("label[for=sv4]"); assert pg.text_content("#sevName") == "Harmful"
    pg.click("#reportForm [type=submit]"); pg.wait_for_timeout(400)
    assert "Confirm it instead" in pg.text_content("#reportMsg"), pg.text_content("#reportMsg")
    pg.locator("#dupBox [data-dup-confirm]").click(); pg.wait_for_timeout(600)
    assert pg.locator(".report-card", has_text="Seed report").locator(".conf b").text_content() == "1"
    pg.select_option("#reportCategory", "Air"); pg.wait_for_timeout(500)
    assert not pg.is_visible("#dupBox")                             # басқа санат -> дубликат емес
    pg.click("#reportForm [type=submit]"); pg.wait_for_timeout(600)
    assert "Thanks" in pg.text_content("#reportMsg"), pg.text_content("#reportMsg")
    card = pg.locator(".report-card", has_text="Same trash")
    assert card.locator(".sev i.on").count() == 4

    step("city pulse + sort + leaderboard")
    assert pg.text_content("#ecoIndex").isdigit(), pg.text_content("#ecoIndex")
    assert "Alice A" in pg.text_content("#leaderboard")
    pg.select_option("#fSort", "priority")
    assert "Same trash" in pg.locator(".report-card").first.text_content()   # severity 4 -> ең шұғыл
    assert pg.locator("#queueList li").count() >= 2

    step("my garden: points, level and badges for alice")
    assert int(pg.text_content("#gardenPoints")) > 0, pg.text_content("#gardenPoints")
    assert pg.locator("#badges .badge-item.earned").count() >= 2
    assert pg.get_attribute("#gardenPlant", "data-level") in ("1", "2")
    assert pg.is_visible("#tipCard")                                  # кеңестер жіберуден кейін

    step("EcoCoin: wallet, cashback meter, shop")
    assert int(pg.text_content("#coinBalance")) >= 10 and pg.is_visible("#coinChip")
    assert "Welcome" in pg.text_content("#txList")
    pg.fill("#reportForm [name=description]", "x" * 30)
    assert "30/80" in pg.text_content("#cbDetailHint") and pg.text_content("#cbTotal") == "+50"
    pg.fill("#reportForm [name=description]", "x" * 90); pg.evaluate("setReportLocation(43.30, 76.80)"); pg.wait_for_timeout(300)
    assert "ok" in pg.get_attribute("#cbDetail", "class") and pg.text_content("#cbTotal") == "+60"
    assert pg.locator("#shopGrid .reward").count() == 5
    assert pg.locator("#shopGrid .need").count() + pg.locator("#shopGrid [data-redeem]").count() == 5

    step("daily game: 8 items, server-scored, once a day")
    bal0 = int(pg.text_content("#coinBalance"))
    pg.click("#gameStart"); pg.wait_for_timeout(400)
    assert pg.is_visible("#gamePlay") and pg.text_content("#gameCount") == "1 / 8"
    for i in range(8):
        pg.keyboard.press(str(i % 5 + 1)); pg.wait_for_timeout(260)
    pg.wait_for_timeout(700)
    assert pg.is_visible("#gameResult"), pg.text_content("#gameStage")
    assert pg.locator("#gameResult .res-list li").count() == 8
    score = int(pg.text_content("#gameResult .score").split("/")[0])
    assert int(pg.text_content("#coinBalance")) == bal0 + 2 * score
    r = pg.evaluate("api('/api/game/submit',{body:{answers:{1:'plastic'}}}).then(r=>r.status)")
    assert r == 409

    step("filters + language")
    pg.select_option("#fStatus", "Open"); assert "Trash at the lake" not in pg.text_content("#reportList"); pg.select_option("#fStatus", "")
    pg.select_option("#language", "kk"); pg.wait_for_timeout(200)
    assert "Хабарламалар" in pg.text_content("nav"); assert "Шешілді" in pg.text_content("#reportList")
    pg.screenshot(path="./shot_kk.png", full_page=True)
    pg.select_option("#language", "en")

    step("signup with Cyrillic / Kazakh username")
    pg.click("#logoutBtn"); pg.wait_for_timeout(300)
    pg.click("#signupBtn"); pg.fill("#authForm [name=email]", "aliya@x.com"); pg.fill("#authForm [name=username]", "Әлия 1")
    pg.fill("#authForm [name=password]", "Құпия2026"); pg.click("#authSubmit")
    assert "letters" in pg.text_content("#authMsg"), pg.text_content("#authMsg")       # бос орын -> түсінікті қате
    pg.fill("#authForm [name=username]", "Әлия_2007"); pg.click("#authSubmit"); pg.wait_for_timeout(700)
    assert not pg.is_visible("#authDialog") and "әлия_2007" in pg.text_content("#authBox"), pg.text_content("#authMsg")

    step("expired token -> 401 handled")
    pg.evaluate("localStorage.setItem('ecopulse-token','bogus')")
    pg.evaluate("api('/auth/me')"); pg.wait_for_timeout(300)
    assert "expired" in pg.text_content("#toast").lower(); assert "Log in" in pg.text_content("#authBox")

    step("server 500 shows request id; API down shows network error + retry")
    r = pg.evaluate("api('/boom')"); assert r["status"] == 500 and "id:" in r["error"], r
    pg.route("http://localhost:8001/**", lambda r: r.abort())
    pg.reload(); pg.wait_for_timeout(800)
    assert pg.is_visible("#loadError"), "load error banner"
    print("   ", pg.text_content("#loadError").strip()[:120])
    assert "not responding" in pg.text_content("#loadError"), pg.text_content("#loadError")
    pg.click("#loginBtn"); pg.fill("#authForm [name=username]", "alice"); pg.fill("#authForm [name=password]", "Passw0rd123")
    pg.click("#authSubmit"); pg.wait_for_timeout(400)
    assert "uvicorn" in pg.text_content("#authMsg"), pg.text_content("#authMsg")
    pg.click("#authClose")
    pg.unroute("http://localhost:8001/**"); pg.click("#retryBtn"); pg.wait_for_timeout(600)
    assert not pg.is_visible("#loadError")

    pg.set_viewport_size({"width": 1300, "height": 900}); pg.goto("http://localhost:5500/#reports"); pg.wait_for_timeout(700)
    pg.screenshot(path="./shot_en.png", full_page=True)
    b.close()

print("JS errors:", errors or "none")
print("ALL OK")
