# EcoPulse

Қоршаған орта хабарламалары, волонтерлер және іс-шаралар платформасы.

**Assignment 8 — Full-Stack Integration & Deployment:** фронтенд FastAPI бэкендке толық қосылды,
JWT аутентификация UI арқылы жұмыс істейді, Assignment 7-дегі рұқсат ережелері интерфейсте сақталады,
жоба бұлтқа деплойлауға дайын (Render: PostgreSQL + API + Static Site).

| Құжат | Мазмұны |
|---|---|
| [`DEPLOYMENT.md`](DEPLOYMENT.md) | Render-ге қадамдық деплой, environment variables, тексеру |
| [`DEBUGGING.md`](DEBUGGING.md) | Табылған және түзетілген қателер, debug құралдары, AI қолдану |
| [`backend/README.md`](backend/README.md) | API, дерекқор схемасы, рұқсаттар матрицасы (Assignment 6–7) |


## v6 жаңартуы: нақты мәселелерді шешетін логика + 3D карта

Жаңа тақырып қосылмады — бәрі өткен тақырыптар негізінде: SQLAlchemy модельдері мен байланыстары,
Alembic migration, Pydantic валидация, service қабатындағы бизнес-ережелер, JWT + рөлдер, SQL агрегаттар,
pytest, fetch арқылы фронтенд интеграциясы.

| Нақты өмірдегі мәселе | Шешімі | API |
|---|---|---|
| Бір қоқыс үйіндісі туралы ондаған адам бөлек хабарлама жазады | **Дубликат тексеру**: 100 м радиуста бірдей санаттағы ашық мәселе болса → `409`, оның орнына растау ұсынылады. Форма картадан нүкте таңдағанда алдын ала ескертеді | `GET /api/reports/nearby`, `POST /api/reports` |
| Жалған / әсірелеген хабарлама | **Тұрғындардың растауы** («Мен де көрдім»): `report_confirmations` (User N—N Report), өзінікін растауға болмайды, бір адам — бір рет (PK) | `POST/DELETE /api/reports/{id}/confirm`, `GET /api/reports/confirmed-by-me` |
| Қай мәселені бірінші шешу керек? | **severity (1–5)** + **priority** = severity·12 + растаулар·6 + min(ашық күндер, 30)·1.2; шешілгенде 0 | `?sort=priority` |
| Кімді жіберген дұрыс? | **Диспетчер**: сол қаладағы волонтерлер — алдымен бос (<3 тапсырма), сосын дағдысы санатқа сәйкес, сосын жүктемесі аз | `GET /api/reports/{id}/candidates` (admin) |
| Қала экологиясы жақсарып жатыр ма? | **Eco Index (0–100)** = 45% шешілген үлесі + 35% ашық мәселелер ауырлығы + 20% шешу жылдамдығы; санаттар, ~1 км ошақтар (hotspots), волонтерлер рейтингі | `GET /api/stats/insights?city=Almaty` |

**Дерекқор:** `alembic/versions/0003_severity_confirmations.py` — `reports.severity` (CHECK 1..5) және
`report_confirmations` кестесі. Деплойда `alembic upgrade head` автоматты орындалады (`start.sh`).

**Тесттер:** `backend/tests/test_upgrade.py` — 12 жаңа тест (severity, дубликат, nearby, растау, priority сұрыптау,
candidates, insights). `qa/e2e_frontend.py` — 17 сценарий, жаңа функциялар қоса.

**Фронтенд (дизайн):**
- **3D карта** — MapLibre GL JS + OpenFreeMap (API кілт керек емес): 3D ғимараттар, әр хабарлама — биіктігі
  priority-ге тең жарқыраған баған (түсі — статус), ластану жылу картасы, ошақтар, іс-шаралар маркерлері,
  2D/3D ауыстыру, камераның айналуы, «ұшып бару». Кітапхана жүктелмесе — сайт картасыз жұмыс істей береді.
- «Қала пульсі»: Eco Index шкаласы, метрикалар, санаттар, ошақтар, басымдық кезегі.
- Тікер (соңғы белсенділік), «Батырлар» рейтингі, тағайындау терезесінде үміткер карточкалары.
- Қараңғы «түнгі қала» стилі, EN / RU / ҚАЗ аудармалары, мобильді нұсқа.

**Демо деректермен көру (бэкендсіз):** `MOCK_DEMO=1 node qa/mock_api.js frontend` → http://localhost:5500


## v7: табиғи дизайн және пайдаланушыны қызықтыратын функциялар

| Функция | Не береді | Қалай жасалған |
|---|---|---|
| **Менің бағым** | Әр әрекетке ұпай: хабарлама +5, растау +2, хабарламаң шешілді +3, іс-шара +4, мәселені өзің шештің +10. Өсімдік өседі: тұқым → өскін → көшет → алма ағашы → орман. 7 белгі (badge) | `GET /api/me/impact` — SQL COUNT агрегаттары, жаңа кесте жоқ (`impact_service.py`) |
| **Жапырақ жаңбыры** | Хабарлама, растау, шешу, деңгей өскенде — кішкене қуаныш | CSS анимация, `prefers-reduced-motion` ескеріледі |
| **Қалай жұмыс істейді** | 3 қадам: белгіле → көршілер растайды → волонтер түзетеді | статикалық блок, 3 тілде |
| **Кеңестер** | Хабарлама жібергеннен кейін санатқа сай не істеуге болады + 112 / 109 | i18n |
| **Жанымда (1 км)** | Геолокация бойынша жақын мәселелер | бар `GET /api/reports/nearby?radius=1000` |
| **Сілтеме** | `…/#r-12` — көршіге жіберуге болады, ашқанда карточка мен карта сол жерге апарады | клиент жағы |

**Дизайн «Алматы түнде»:** толық экранды қараңғы 3D карта, үстінде Алатау силуэті (қарлы шыңдар), фонда топографиялық изосызықтар (`frontend/topo.svg`).
Түстер: қала шамдарындай янтарь, мұздық көгі, мүк жасылы. Қаріптер: Inter Tight + Lora italic + JetBrains Mono (қазақ әріптерін қолдайды).
Қызғалдақ, алма бұтағы, өсімдік деңгейлері — қолмен салынған SVG. Эмодзи иконкалар SVG-ге ауыстырылды.


## v9: EcoCoin кэшбэк + «Дұрыс сұрыпта» ойыны (бірінші қара-жасыл дизайн)

**Идея:** адамдар мәселені байқайды, бірақ хабарламайды — «маған не пайда?». Енді жағдайды толық сипаттап,
көршілер растаса — EcoCoin кэшбэк түседі, оны серіктестердің сыйлықтарына айырбастауға болады.

| Әрекет | EcoCoin | Алаяқтықтан қорғау |
|---|---|---|
| Тіркелу | +10 | бір рет |
| Хабарламаңызды 2 көрші растады | +20 | монета **тек растаудан кейін** — жалған хабарламаға ештеңе жоқ |
| Толық сипаттама (≥ 80 таңба) + картадағы нүкте | +10 | тек расталған хабарламаға |
| Хабарламаңыз шешілді | +30 | қайта ашып-шешсе екінші рет төленбейді |
| Волонтер ретінде мәселені шештіңіз | +50 | бір хабарлама — бір рет |
| Көршінің хабарламасын растау | +2 | күніне 10-нан аспайды, растап-алып тастау «фармы» жұмыс істемейді |
| Күнделікті ойын, әр дұрыс жауап | +2 (max 16) | күніне бір раунд, жауапты **сервер** тексереді |

**Бэкенд:** `coin_transactions` (ledger, баланс = SUM, `(user_id, reason, ref_id)` бірегей), `rewards`, `redemptions`
(бірегей промокод `ECO-XXXXXX-XXXX`), `game_rounds` (`(user_id, day)` бірегей). Migration `0004`.
Айырбастау кезінде user жолы `SELECT … FOR UPDATE` арқылы құлыпталады — монетаны екі рет жұмсау мүмкін емес.
Endpoint-тер: `GET /api/wallet`, `GET/POST/PATCH /api/rewards` (құру/өзгерту — тек admin), `POST /api/rewards/{id}/redeem`,
`POST /api/game/start`, `POST /api/game/submit`. Тесттер: `backend/tests/test_rewards.py` (11 тест).

**Фронтенд:** хабарлама формасында тірі «кэшбэк есептегіші», мәзірде EcoCoin балансы, әмиян + тарих,
сыйлықтар дүкені, промокодтар, 16 заттан тұратын сұрыптау ойыны (1–5 пернелерімен де ойнауға болады), монета жаңбыры.
Сыйлықтар серіктестері — демо (нақты компаниялар емес).

## Архитектура
```
 Браузер (frontend/)                       FastAPI (backend/)                 PostgreSQL
 index.html + app.js ──fetch + JWT──►  /auth/*  /api/*  (CORS)  ──SQLAlchemy──►  users, reports,
 config.js: API_BASE                   routers → services → models               volunteers, events,
 api.js: Bearer токен, қате өңдеу      Alembic migration-дар                      registrations
```
Фронтенд екі режимде жұмыс істейді:
1. **Бір домен** — FastAPI `frontend/` папкасын өзі береді (`API_BASE = ""`), CORS керек емес.
2. **Бөлек домендер** — фронтенд Static Site-та, `config.js`-тегі `API_BASE` бэкенд URL-ін көрсетеді,
   бэкенд `CORS_ORIGINS` арқылы сол доменге рұқсат береді.

## Құрылым
```
ecopulse-project/
├── render.yaml            # Render Blueprint: DB + API + фронтенд
├── backend/
│   ├── main.py            # CORS, request-id лог, қате өңдегіштер, фронтендті беру
│   ├── start.sh           # деплой старты: alembic upgrade → seed → uvicorn
│   ├── Dockerfile         # балама деплой (Railway / Fly.io / VPS)
│   ├── app/               # config, models, schemas, routers, services, permissions
│   └── tests/             # pytest (auth, permissions, api, integration)
├── frontend/
│   ├── index.html, style.css
│   ├── config.js          # API_BASE (деплойда build.sh жасайды)
│   ├── build.sh           # API_BASE_URL env → config.js
│   ├── api.js             # API клиенті: JWT, timeout, қате форматы, 401 өңдеу
│   ├── i18n.js            # EN / RU / ҚАЗ
│   ├── app.js             # карта, хабарламалар, іс-шаралар, профиль, admin панелі
│   └── auth.js            # тіркелу / кіру / шығу
├── qa/                    # фронтендтің E2E тесті (Playwright + жалған API)
└── .github/workflows/ci.yml
```

## Интерфейстегі функциялар
| Функция | Кім | API |
|---|---|---|
| Тіркелу / кіру / шығу, сессия бітсе автоматты шығу | барлығы | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` |
| Карта: хабарламалар (статус түсімен) және іс-шаралар; картаны басып орын таңдау | барлығы | `GET /api/reports`, `GET /api/events` |
| Статистика | барлығы | `GET /api/stats` |
| Хабарлама жіберу | кірген user | `POST /api/reports` |
| Хабарламаларды сүзу (статус, санат, іздеу, «тек менікі») | барлығы | клиент жағында |
| Өз хабарламасын өзгерту / өшіру | иесі, admin | `PATCH/DELETE /api/reports/{id}` |
| Волонтер тағайындау, қайта ашу | admin | `POST .../assign`, `PATCH .../reopen` |
| Шешілді деп белгілеу | тағайындалған волонтер, admin | `PATCH .../resolve` |
| Волонтер профилін құру / өзгерту / өшіру | кірген user (тек өзінікі) | `POST/PATCH/DELETE /api/volunteers` |
| Іс-шараға тіркелу / бас тарту | профилі бар user | `POST/DELETE /api/events/{id}/registrations` |
| Қатысушыларды көру | кірген user | `GET /api/events/{id}/volunteers` |
| Іс-шара құру / өшіру | admin | `POST/DELETE /api/events` |
| Пайдаланушылар тізімі, рөл өзгерту | admin | `GET /api/users`, `PATCH /api/users/{id}/role` |

Батырмалар рұқсат ережелері бойынша көрсетіледі/жасырылады, бірақ **нақты тексеру әрқашан серверде**:
UI-ды айналып өтсе де, бэкенд 401/403 қайтарады.

**Қате өңдеу (UI):** 401 → логин терезесі; 403/404/409 → сервер хабарламасы; 422 → өріс атымен
валидация қатесі; 5xx → «Server error (id: …)»; желі жоқ / timeout → баннер + «Қайталау»;
сервер ұзақ оянса (тегін хостинг) → «Connecting to the server…» баннері. Сұраныс кезінде батырма өшеді.

## Локалда іске қосу (Mac / Linux)
```bash
cd backend
docker compose up -d              # PostgreSQL
cp .env.example .env              # SECRET_KEY және ADMIN_* мәндерін өзгертіңіз
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head              # кестелер
python -m app.seed                # демо деректер + admin
uvicorn main:app --reload
```
- Сайт (бір домен режимі): http://127.0.0.1:8000
- Swagger: http://127.0.0.1:8000/docs

**Бөлек домен режимін локалда тексеру:**
```bash
cd frontend
API_BASE_URL=http://127.0.0.1:8000 sh build.sh   # config.js жаңарады
python3 -m http.server 5500                       # http://localhost:5500
# соңында config.js-ті қайтарыңыз: sh build.sh  (API_BASE_URL-сіз)
```

## Тесттер
```bash
cd backend && pip install -r requirements-dev.txt && pytest
```
- `tests/test_auth.py`, `test_permissions.py`, `test_api.py` — Assignment 7
- `tests/test_integration.py` — CORS, `DATABASE_URL` нормализациясы, фронтендті беру, request-id, фронтенд сұраныстар тізбегі

**QA (фронтенд E2E):** `qa/` ішінде — нақты Chromium браузерде 14 сценарий (тіркелу, хабарлама,
профиль, іс-шара, admin, рөлдер, 401/500/желі қатесі, тіл ауыстыру):
```bash
node qa/mock_api.js frontend &                     # 5500 фронтенд, 8001 жалған API
pip install playwright && playwright install chromium
cd qa && python e2e_frontend.py
```
