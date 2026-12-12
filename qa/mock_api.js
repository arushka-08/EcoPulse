// QA үшін жалған API (FastAPI жоқ ортада фронтендті тексеру үшін). Бөлек порттарда:
// 5500 - статикалық фронтенд (config.js -> http://localhost:8001), 8001 - API + CORS
const http = require("http"), fs = require("fs"), path = require("path");
const FRONT = process.argv[2];
let id = { u: 1, r: 1, v: 1, e: 1 };
const users = [], reports = [], vols = [], events = [], regs = [], confs = []; // confs: {report_id, user_id}
const txs = [], redemptions = [], rounds = [];
const EARN = { welcome: 10, confirm: 2, report_verified: 20, detail_bonus: 10, report_resolved: 30, volunteer_fix: 50, game_per_answer: 2 };
const GAME = { 1: "plastic", 2: "plastic", 3: "plastic", 4: "paper", 5: "paper", 6: "paper", 7: "glass", 8: "glass", 9: "organic", 10: "organic", 11: "organic", 12: "hazardous", 13: "hazardous", 14: "hazardous", 15: "paper", 16: "glass" };
const rewards = [["eco_lecture", "Ticket to an eco lecture", "EcoPulse community", "A free seat at the monthly open lecture about urban ecology.", 40, null], ["coffee_own_cup", "Coffee in your own cup", "Partner café (demo)", "One filter coffee when you bring a reusable cup.", 60, 50], ["bike_30", "30-minute city bike ride", "Bike sharing partner (demo)", "One 30-minute ride on a shared city bike.", 80, 100], ["eco_bag", "Reusable shopping bag", "EcoPulse community", "A strong canvas bag made from recycled cotton.", 120, 30], ["plant_tree", "A tree planted in your name", "Tree planting volunteers", "Volunteers plant a tree at the next planting weekend and tag it with your name.", 200, null]]
  .map(([code, title, partner, description, cost, stock], i) => ({ id: i + 1, code, title, partner, description, cost, stock, active: true }));
let txId = 1;
const bal = uid => txs.filter(t => t.user_id === uid).reduce((a, t) => a + t.amount, 0);
const award = (uid, reason, ref = 0, amount) => { if (!uid || txs.some(t => t.user_id === uid && t.reason === reason && t.ref_id === ref)) return 0; const v = amount ?? EARN[reason]; txs.push({ id: txId++, user_id: uid, amount: v, reason, ref_id: ref, created_at: new Date().toISOString() }); return v; };
const todayStr = () => new Date(Date.now() + 5 * 36e5).toISOString().slice(0, 10);
const tokens = {};
function addUser(email, username, password, role = "user") { const u = { id: id.u++, email, username, password, role, is_active: true, created_at: new Date().toISOString() }; users.push(u); award(u.id, "welcome"); return u; }
addUser("admin@x.com", "admin", "Admin12345", "admin");
events.push({ id: id.e++, title: "Almaty Park Cleanup", description: "Cleanup day", city: "Almaty", country: "Kazakhstan", event_date: "2030-01-10", lat: 43.2, lng: 76.9, capacity: 2 });
reports.push({ id: id.r++, title: "Seed report", description: "Seeded one", category: "Waste", city: "Almaty", country: "Kazakhstan", lat: 43.22, lng: 76.93, status: "Open", severity: 3, assigned_volunteer_id: null, owner_id: null, created_at: new Date().toISOString(), resolved_at: null });
if (process.env.MOCK_DEMO) {   // скриншоттар/демо үшін толық деректер
  const ago = d => new Date(Date.now() - d * 864e5).toISOString();
  [["Smog over the city centre", "Heavy smog in the morning, hard to breathe.", "Air", 43.2567, 76.9286, 5, 2],
   ["Illegal dump behind the market", "Construction debris and tyres dumped overnight.", "Waste", 43.2655, 76.945, 4, 4],
   ["Oil film on Sairan lake", "Rainbow film on the water near the south shore.", "Water", 43.239, 76.8705, 4, 1],
   ["Coal smoke from private houses", "Dense black smoke every evening in the district.", "Air", 43.201, 76.859, 5, 12],
   ["Overflowing bins at the bus stop", "Bins not collected for a week, smell is strong.", "Waste", 43.2465, 76.9455, 2, 3],
   ["Sewage leak into Bolshaya Almatinka", "Grey water flowing from a pipe into the river.", "Water", 43.224, 76.899, 5, 5],
   ["Trees cut for a parking lot", "Mature elms removed without notice.", "Green space", 43.255, 76.912, 3, 7],
   ["Burning leaves in the yard", "Neighbours burn fallen leaves every weekend.", "Air", 43.216, 76.933, 2, 1],
   ["Broken trees in the park", "Several young trees were damaged after the storm.", "Green space", 43.233, 76.957, 2, 9]]
    .forEach(([title, description, category, lat, lng, severity, d]) => reports.push({ id: id.r++, title, description, category, city: "Almaty", country: "Kazakhstan", lat, lng, status: "Open", severity, assigned_volunteer_id: null, owner_id: null, created_at: ago(d), resolved_at: null }));
  const u1 = addUser("dana@x.com", "dana", "Passw0rd123"), u2 = addUser("arman@x.com", "arman", "Passw0rd123"), u3 = addUser("aigerim@x.com", "aigerim", "Passw0rd123");
  vols.push({ id: id.v++, name: "Dana K.", email: u1.email, city: "Almaty", country: "Kazakhstan", skills: "River cleanup, recycling", user_id: u1.id, created_at: ago(30) },
            { id: id.v++, name: "Arman S.", email: u2.email, city: "Almaty", country: "Kazakhstan", skills: "Tree planting", user_id: u2.id, created_at: ago(20) },
            { id: id.v++, name: "Aigerim T.", email: u3.email, city: "Almaty", country: "Kazakhstan", skills: "Air sensors", user_id: u3.id, created_at: ago(10) });
  reports.push({ id: id.r++, title: "Plastic on the Esentai bank", description: "Bags and bottles along the riverbank.", category: "Waste", city: "Almaty", country: "Kazakhstan", lat: 43.2187, lng: 76.9286, status: "Resolved", severity: 3, assigned_volunteer_id: 1, owner_id: null, created_at: ago(8), resolved_at: ago(7) },
               { id: id.r++, title: "Garbage in Gorky park", description: "Picnic waste left near the pond.", category: "Waste", city: "Almaty", country: "Kazakhstan", lat: 43.2605, lng: 76.9705, status: "Resolved", severity: 2, assigned_volunteer_id: 1, owner_id: null, created_at: ago(6), resolved_at: ago(5) },
               { id: id.r++, title: "Dead trees on Abay avenue", description: "Dry trees must be replaced.", category: "Green space", city: "Almaty", country: "Kazakhstan", lat: 43.2405, lng: 76.917, status: "In Progress", severity: 3, assigned_volunteer_id: 2, owner_id: null, created_at: ago(5), resolved_at: null });
  events.push({ id: id.e++, title: "Tree Planting Weekend", description: "Plant native trees with local volunteers.", city: "Almaty", country: "Kazakhstan", event_date: "2030-01-17", lat: 43.225, lng: 76.956, capacity: 15 },
              { id: id.e++, title: "Sairan Lake Cleanup", description: "Shoreline cleanup and water sampling.", city: "Almaty", country: "Kazakhstan", event_date: "2030-01-24", lat: 43.2395, lng: 76.8725, capacity: 30 });
  regs.push({ event_id: 2, volunteer_id: 2 }, { event_id: 1, volunteer_id: 3 }, { event_id: 2, volunteer_id: 1 });
  [[2, u1], [2, u2], [2, u3], [4, u1], [7, u2], [7, u3], [3, u1]].forEach(([rid, u]) => confs.push({ report_id: rid, user_id: u.id }));
  award(u1.id, "volunteer_fix", 11); award(u1.id, "volunteer_fix", 12); award(u1.id, "confirm", 2); award(u1.id, "confirm", 4); award(u1.id, "game", 99, 12);
}
const evOut = e => { const c = regs.filter(r => r.event_id === e.id).length; return { ...e, registered_count: c, spots_left: e.capacity - c }; };
const userOut = u => { const { password, ...rest } = u; return rest; };
const confCount = r => confs.filter(c => c.report_id === r.id).length;
const prio = r => r.status === "Resolved" ? 0 : Math.round((r.severity * 12 + confCount(r) * 6 + Math.min((Date.now() - new Date(r.created_at)) / 864e5, 30) * 1.2) * 10) / 10;
const repOut = r => ({ ...r, confirmations: confCount(r), priority: prio(r) });
const hav = (a, b, c, d) => { const R = 6371000, p1 = a * Math.PI / 180, p2 = c * Math.PI / 180, dp = p2 - p1, dl = (d - b) * Math.PI / 180; const x = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2; return 2 * R * Math.asin(Math.sqrt(x)); };
const nearby = (lat, lng, rad, cat) => reports.filter(r => r.lat != null && r.status !== "Resolved" && (!cat || r.category === cat)).map(r => ({ ...repOut(r), distance_m: Math.round(hav(lat, lng, r.lat, r.lng)) })).filter(r => r.distance_m <= rad).sort((a, b) => a.distance_m - b.distance_m);
function insights(city) {
  const rs = reports.filter(r => !city || r.city.toLowerCase() === city.toLowerCase()), act = rs.filter(r => r.status !== "Resolved");
  const by_category = {}; ["Waste", "Air", "Water", "Green space", "Other"].forEach(c => by_category[c] = { total: rs.filter(r => r.category === c).length, open: act.filter(r => r.category === c).length });
  const by_severity = {}; [1, 2, 3, 4, 5].forEach(n => by_severity[n] = act.filter(r => r.severity === n).length);
  const load = act.reduce((a, r) => a + r.severity, 0), res = rs.filter(r => r.status === "Resolved");
  const hrs = res.filter(r => r.resolved_at).map(r => (new Date(r.resolved_at) - new Date(r.created_at)) / 36e5);
  const avg = hrs.length ? Math.round(hrs.reduce((a, b) => a + b, 0) / hrs.length * 10) / 10 : null, rate = rs.length ? Math.round(res.length / rs.length * 1000) / 1000 : 0;
  const speed = avg == null ? .5 : Math.max(0, Math.min(1, 1 - (avg - 24) / (14 * 24 - 24)));
  const eco = Math.round(100 * (.45 * (rs.length ? rate : 1) + .35 * (1 - Math.min(1, load / 40)) + .2 * speed));
  const cells = {}; act.filter(r => r.lat != null).forEach(r => { const k = Math.round(r.lat / .01) + ":" + Math.round(r.lng / .01); const c = cells[k] = cells[k] || { lat: 0, lng: 0, ids: [], sev: 0, cats: {} }; c.lat += r.lat; c.lng += r.lng; c.ids.push(r.id); c.sev += r.severity; c.cats[r.category] = (c.cats[r.category] || 0) + 1; });
  const hotspots = Object.values(cells).map(c => ({ lat: c.lat / c.ids.length, lng: c.lng / c.ids.length, count: c.ids.length, open: c.ids.length, severity_sum: c.sev, top_category: Object.keys(c.cats).sort((a, b) => c.cats[b] - c.cats[a])[0], report_ids: c.ids })).sort((a, b) => b.severity_sum - a.severity_sum || b.count - a.count).slice(0, 6);
  const leaderboard = vols.filter(v => !city || v.city.toLowerCase() === city.toLowerCase()).map(v => { const r = reports.filter(x => x.assigned_volunteer_id === v.id && x.status === "Resolved").length, a = reports.filter(x => x.assigned_volunteer_id === v.id && x.status === "In Progress").length, e = regs.filter(x => x.volunteer_id === v.id).length; return { volunteer_id: v.id, name: v.name, city: v.city, resolved: r, events: e, active: a, points: 10 * r + 4 * e + 2 * a }; }).sort((a, b) => b.points - a.points || a.name.localeCompare(b.name)).slice(0, 8);
  return { city: city || null, eco_index: eco, resolution_rate: rate, avg_resolution_hours: avg, open_severity_load: load, by_category, by_severity, hotspots, leaderboard };
}

function send(res, status, data) { res.writeHead(status, { "Content-Type": "application/json", "Access-Control-Allow-Origin": "*", "Access-Control-Expose-Headers": "X-Request-ID", "X-Request-ID": "mock" + Math.random().toString(16).slice(2, 8) }); res.end(data === undefined ? "" : JSON.stringify(data)); }
const err = (res, s, d) => send(res, s, { detail: d });

http.createServer((req, res) => {
  const fp = path.join(FRONT, req.url.split("?")[0] === "/" ? "index.html" : req.url.split("?")[0]);
  if (fs.existsSync(fp) && fs.statSync(fp).isFile()) {
    const type = { ".html": "text/html", ".js": "application/javascript", ".css": "text/css", ".svg": "image/svg+xml" }[path.extname(fp)] || "text/plain";
    res.writeHead(200, { "Content-Type": type });
    return res.end(req.url.startsWith("/config.js") ? 'window.ECOPULSE_API_BASE="http://localhost:8001";' : fs.readFileSync(fp));
  }
  res.writeHead(404); res.end();
}).listen(5500);

http.createServer((req, res) => {
  if (req.method === "OPTIONS") { res.writeHead(204, { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "Authorization, Content-Type", "Access-Control-Allow-Methods": "GET,POST,PATCH,DELETE" }); return res.end(); }
  let raw = ""; req.on("data", c => raw += c); req.on("end", () => {
    const url = new URL(req.url, "http://x"), p = url.pathname, m = req.method;
    let body = {}; try { body = req.headers["content-type"]?.includes("json") ? JSON.parse(raw || "{}") : Object.fromEntries(new URLSearchParams(raw)); } catch (e) { }
    const tok = (req.headers.authorization || "").replace("Bearer ", ""); const me = tokens[tok];
    const need = () => { if (!me) { err(res, 401, "Not authenticated."); return false; } return true; };
    const admin = () => { if (!need()) return false; if (me.role !== "admin") { err(res, 403, "Administrator privileges required."); return false; } return true; };
    let mm;
    if (p === "/api/stats") { const by = { "Open": 0, "In Progress": 0, "Resolved": 0 }; reports.forEach(r => by[r.status]++); return send(res, 200, { reports_total: reports.length, reports_by_status: by, volunteers_total: vols.length, events_total: events.length, registrations_total: regs.length }); }
    if (p === "/auth/register") { if (users.find(u => u.email === body.email)) return err(res, 409, "This email is already registered."); if ((body.password || "").length < 8) return send(res, 422, { detail: [{ loc: ["body", "password"], msg: "String should have at least 8 characters" }] }); return send(res, 201, userOut(addUser(body.email, body.username.toLowerCase(), body.password))); }
    if (p === "/auth/login") { const u = users.find(u => (u.username === body.username.toLowerCase() || u.email === body.username) && u.password === body.password); if (!u) return err(res, 401, "Incorrect username/email or password."); const tk = "tk" + u.id + Math.random(); tokens[tk] = u; return send(res, 200, { access_token: tk, token_type: "bearer" }); }
    if (p === "/auth/me") { if (!need()) return; return send(res, 200, userOut(me)); }
    if (p === "/api/rewards" && m === "GET") return send(res, 200, rewards.filter(r => r.active));
    let rm = p.match(/^\/api\/rewards\/(\d+)\/redeem$/);
    if (rm && m === "POST") { if (!need()) return; const rw = rewards.find(x => x.id === +rm[1]); if (!rw) return err(res, 404, "Reward not found."); if (rw.stock !== null && rw.stock <= 0) return err(res, 409, "This reward is out of stock."); const have = bal(me.id); if (have < rw.cost) return err(res, 422, `Not enough EcoCoins: you have ${have}, this reward costs ${rw.cost}.`);
      const red = { id: redemptions.length + 1, user_id: me.id, reward_id: rw.id, code: "ECO-" + Math.random().toString(16).slice(2, 8).toUpperCase() + "-" + Math.random().toString(16).slice(2, 6).toUpperCase(), cost: rw.cost, created_at: new Date().toISOString() }; redemptions.push(red); if (rw.stock !== null) rw.stock--; award(me.id, "redeem", red.id, -rw.cost); return send(res, 201, red); }
    if (p === "/api/wallet") { if (!need()) return; const rnd = rounds.find(x => x.user_id === me.id && x.day === todayStr());
      return send(res, 200, { balance: bal(me.id), earned_total: txs.filter(t => t.user_id === me.id && t.amount > 0).reduce((a, t) => a + t.amount, 0), transactions: txs.filter(t => t.user_id === me.id).slice().reverse().slice(0, 30), redemptions: redemptions.filter(x => x.user_id === me.id).reverse().map(x => { const rw = rewards.find(r => r.id === x.reward_id); return { ...x, reward_code: rw.code, reward_title: rw.title, partner: rw.partner }; }), game_played_today: !!(rnd && rnd.score !== null), earn_rules: EARN, verify_threshold: 2, detail_min_chars: 80, confirm_daily_cap: 10 }); }
    if (p === "/api/game/start" && m === "POST") { if (!need()) return; let rnd = rounds.find(x => x.user_id === me.id && x.day === todayStr());
      if (!rnd) { const ids = Object.keys(GAME).map(Number).sort(() => Math.random() - .5).slice(0, 8); rnd = { id: rounds.length + 1, user_id: me.id, day: todayStr(), items: ids, score: null }; rounds.push(rnd); }
      return send(res, 200, { round_id: rnd.id, day: rnd.day, bins: ["plastic", "paper", "glass", "organic", "hazardous"], items: rnd.items, finished: rnd.score !== null, score: rnd.score }); }
    if (p === "/api/game/submit" && m === "POST") { if (!need()) return; const rnd = rounds.find(x => x.user_id === me.id && x.day === todayStr()); if (!rnd) return err(res, 404, "Start today's round first."); if (rnd.score !== null) return err(res, 409, "You have already played today. Come back tomorrow!");
      const a = body.answers || {}; if (Object.keys(a).length !== rnd.items.length || rnd.items.some(i => !(i in a))) return err(res, 422, "Answer every item of today's round exactly once.");
      const results = rnd.items.map(i => ({ item_id: i, answer: a[i], correct: GAME[i], ok: a[i] === GAME[i] })); rnd.score = results.filter(x => x.ok).length; const coins = rnd.score ? award(me.id, "game", rnd.id, rnd.score * 2) : 0;
      return send(res, 200, { score: rnd.score, total: rnd.items.length, coins, results, balance: bal(me.id) }); }
    if (p === "/api/me/impact") { if (!need()) return;
      const v = vols.find(x => x.user_id === me.id), rep = reports.filter(r => r.owner_id === me.id).length, own = reports.filter(r => r.owner_id === me.id && r.status === "Resolved").length, cf = confs.filter(c => c.user_id === me.id).length;
      const tr = v ? reports.filter(r => r.assigned_volunteer_id === v.id && r.status === "Resolved").length : 0, ev = v ? regs.filter(r => r.volunteer_id === v.id).length : 0;
      const pts = rep * 5 + cf * 2 + own * 3 + tr * 10 + ev * 4, L = [[0, "seed"], [10, "sprout"], [30, "sapling"], [70, "tree"], [150, "forest"]];
      let i = 0; L.forEach((l, k) => { if (pts >= l[0]) i = k; }); const nx = L[i + 1] ? L[i + 1][0] : null;
      const b = [["first_seed", rep, 1], ["sharp_eye", cf, 5], ["voice_heard", own, 1], ["guardian", rep, 5], ["team_player", ev, 1], ["fixer", tr, 1], ["forest_keeper", tr, 5]];
      return send(res, 200, { points: pts, level: i, level_code: L[i][1], next_level_points: nx, level_progress: nx ? (pts - L[i][0]) / (nx - L[i][0]) : 1,
        stats: { reports: rep, own_resolved: own, confirmations: cf, tasks_resolved: tr, events: ev, is_volunteer: !!v }, badges: b.map(([code, val, t]) => ({ code, value: Math.min(val, t), target: t, earned: val >= t })) }); }
    if (p === "/api/stats/insights") return send(res, 200, insights(url.searchParams.get("city")));
    if (p === "/api/reports" && m === "GET") return send(res, 200, [...reports].reverse().map(repOut));
    if (p === "/api/reports/nearby") return send(res, 200, nearby(+url.searchParams.get("lat"), +url.searchParams.get("lng"), +(url.searchParams.get("radius") || 100), url.searchParams.get("category")));
    if (p === "/api/reports/confirmed-by-me") { if (!need()) return; return send(res, 200, confs.filter(c => c.user_id === me.id).map(c => c.report_id)); }
    if (p === "/api/reports" && m === "POST") { if (!need()) return;
      if (body.lat != null) { const d = nearby(body.lat, body.lng, 100, body.category)[0]; if (d) return err(res, 409, `Similar report #${d.id} "${d.title}" is already open ${d.distance_m} m away. Confirm it instead of creating a duplicate.`); }
      const r = { id: id.r++, severity: 2, ...body, status: "Open", assigned_volunteer_id: null, owner_id: me.id, created_at: new Date().toISOString(), resolved_at: null }; reports.push(r); return send(res, 201, repOut(r)); }
    if ((mm = p.match(/^\/api\/reports\/(\d+)(\/(\w+))?$/))) {
      const r = reports.find(x => x.id === +mm[1]); if (!r) return err(res, 404, "Report not found."); if (!need()) return;
      const act = mm[3];
      if (act === "confirm" && m === "POST") { if (r.owner_id === me.id) return err(res, 422, "You cannot confirm your own report."); if (r.status === "Resolved") return err(res, 409, "This report is already resolved."); if (confs.some(c => c.report_id === r.id && c.user_id === me.id)) return err(res, 409, "You have already confirmed this report."); confs.push({ report_id: r.id, user_id: me.id }); award(me.id, "confirm", r.id); if (confCount(r) >= 2 && r.owner_id) { award(r.owner_id, "report_verified", r.id); if ((r.description || "").length >= 80 && r.lat != null) award(r.owner_id, "detail_bonus", r.id); } return send(res, 200, repOut(r)); }
      if (act === "confirm" && m === "DELETE") { const i = confs.findIndex(c => c.report_id === r.id && c.user_id === me.id); if (i < 0) return err(res, 404, "You have not confirmed this report."); confs.splice(i, 1); return send(res, 200, repOut(r)); }
      if (act === "candidates") { if (me.role !== "admin") return err(res, 403, "Administrator privileges required."); const kw = { Waste: ["clean", "waste", "recycl"], Air: ["air", "sensor"], Water: ["water", "river", "lake"], "Green space": ["plant", "tree"], Other: [] }[r.category] || [];
        return send(res, 200, vols.filter(v => v.city.toLowerCase() === r.city.toLowerCase()).map(v => { const a = reports.filter(x => x.assigned_volunteer_id === v.id && x.status === "In Progress").length; return { id: v.id, name: v.name, city: v.city, skills: v.skills || "", active_reports: a, resolved_reports: reports.filter(x => x.assigned_volunteer_id === v.id && x.status === "Resolved").length, skill_match: kw.some(w => (v.skills || "").toLowerCase().includes(w)), available: a < 3 }; }).sort((x, y) => (y.available - x.available) || (y.skill_match - x.skill_match) || (x.active_reports - y.active_reports))); }
      if (!act && m === "PATCH") { if (me.role !== "admin" && r.owner_id !== me.id) return err(res, 403, "You can only edit your own reports."); Object.assign(r, body); return send(res, 200, repOut(r)); }
      if (!act && m === "DELETE") { if (me.role !== "admin" && r.owner_id !== me.id) return err(res, 403, "You can only delete your own reports."); if (r.status === "In Progress") return err(res, 409, "Report is in progress."); reports.splice(reports.indexOf(r), 1); for (let i = confs.length - 1; i >= 0; i--) if (confs[i].report_id === r.id) confs.splice(i, 1); return send(res, 200, { message: "Report deleted." }); }
      if (act === "assign") { if (me.role !== "admin") return err(res, 403, "Administrator privileges required."); r.assigned_volunteer_id = body.volunteer_id; r.status = "In Progress"; return send(res, 200, repOut(r)); }
      if (act === "resolve") { const v = vols.find(v => v.id === r.assigned_volunteer_id); if (me.role !== "admin" && (!v || v.user_id !== me.id)) return err(res, 403, "Only an administrator or the assigned volunteer can resolve this report."); r.status = "Resolved"; r.resolved_at = new Date().toISOString(); award(r.owner_id, "report_resolved", r.id); if (v && v.user_id !== r.owner_id) award(v.user_id, "volunteer_fix", r.id); return send(res, 200, repOut(r)); }
      if (act === "reopen") { if (me.role !== "admin") return err(res, 403, "Administrator privileges required."); r.status = "Open"; r.assigned_volunteer_id = null; r.resolved_at = null; return send(res, 200, repOut(r)); }
    }
    if (p === "/api/events" && m === "GET") return send(res, 200, events.map(evOut));
    if (p === "/api/events" && m === "POST") { if (!admin()) return; const e = { id: id.e++, lat: null, lng: null, ...body }; events.push(e); return send(res, 201, evOut(e)); }
    if ((mm = p.match(/^\/api\/events\/(\d+)$/)) && m === "DELETE") { if (!admin()) return; const e = events.find(x => x.id === +mm[1]); if (regs.some(r => r.event_id === e.id)) return err(res, 409, "Event has registered volunteers. Unregister them first."); events.splice(events.indexOf(e), 1); return send(res, 200, { message: "Event deleted." }); }
    if ((mm = p.match(/^\/api\/events\/(\d+)\/volunteers$/))) { if (!need()) return; return send(res, 200, regs.filter(r => r.event_id === +mm[1]).map(r => vols.find(v => v.id === r.volunteer_id))); }
    if ((mm = p.match(/^\/api\/events\/(\d+)\/registrations$/))) { if (!need()) return; const e = events.find(x => x.id === +mm[1]); if (regs.some(r => r.event_id === e.id && r.volunteer_id === body.volunteer_id)) return err(res, 409, "Volunteer is already registered for this event."); if (regs.filter(r => r.event_id === e.id).length >= e.capacity) return err(res, 409, "Event is full."); regs.push({ event_id: e.id, volunteer_id: body.volunteer_id }); return send(res, 201, { event_id: e.id, volunteer_id: body.volunteer_id, message: "Volunteer registered successfully." }); }
    if ((mm = p.match(/^\/api\/events\/(\d+)\/registrations\/(\d+)$/))) { if (!need()) return; const i = regs.findIndex(r => r.event_id === +mm[1] && r.volunteer_id === +mm[2]); regs.splice(i, 1); return send(res, 200, { message: "Registration cancelled." }); }
    if (p.startsWith("/api/volunteers")) {
      if (!need()) return;
      if (p === "/api/volunteers" && m === "GET") { const c = url.searchParams.get("city"); return send(res, 200, vols.filter(v => !c || v.city.toLowerCase() === c.toLowerCase())); }
      if (p === "/api/volunteers" && m === "POST") { if (vols.find(v => v.user_id === me.id)) return err(res, 409, "You already have a volunteer profile."); const v = { id: id.v++, ...body, email: me.email, user_id: me.id, created_at: new Date().toISOString() }; vols.push(v); return send(res, 201, v); }
      if (p === "/api/volunteers/me") { const v = vols.find(v => v.user_id === me.id); return v ? send(res, 200, v) : err(res, 404, "You do not have a volunteer profile yet."); }
      mm = p.match(/^\/api\/volunteers\/(\d+)$/); const v = vols.find(x => x.id === +mm[1]); if (!v) return err(res, 404, "Volunteer not found.");
      if (m === "GET") return send(res, 200, { ...v, active_reports: reports.filter(r => r.assigned_volunteer_id === v.id && r.status === "In Progress").map(r => r.id), events: regs.filter(r => r.volunteer_id === v.id).map(r => r.event_id) });
      if (m === "PATCH") { Object.assign(v, body); return send(res, 200, v); }
      if (m === "DELETE") { vols.splice(vols.indexOf(v), 1); return send(res, 200, { message: "Volunteer deleted." }); }
    }
    if (p === "/api/users") { if (!admin()) return; return send(res, 200, users.map(userOut)); }
    if ((mm = p.match(/^\/api\/users\/(\d+)\/role$/))) { if (!admin()) return; const u = users.find(x => x.id === +mm[1]); u.role = body.role; return send(res, 200, userOut(u)); }
    if (p === "/boom") return err(res, 500, "Internal server error.");
    err(res, 404, "Not Found");
  });
}).listen(8001, () => console.log("mock up"));
