# Деплой (Render)

Нәтиже: үш ресурс — **PostgreSQL** (`ecopulse-db`), **FastAPI бэкенд** (`ecopulse-api`),
**фронтенд** Static Site (`ecopulse-web`). Барлығы `render.yaml` арқылы бір рет жасалады.

> Render тегін жоспарының шектеулері (тексеріп алыңыз, өзгеруі мүмкін): web service 15 минут
> белсенділіксіз «ұйықтайды», бірінші сұраныс ~30–60 секунд алады (фронтенд осы кезде баннер
> көрсетеді); тегін PostgreSQL-дің мерзімі шектеулі. Ұзақ мерзімге — Neon/Supabase PostgreSQL
> (төменде «Балама» бөлімі).

## 0. GitHub-қа жүктеу
```bash
cd ecopulse-project
git init && git add . && git commit -m "Assignment 8: full-stack integration and deployment"
git branch -M main
git remote add origin https://github.com/<username>/ecopulse.git
git push -u origin main
```
`.env` файлы `.gitignore`-да — құпиялар GitHub-қа түспейді.

## 1. Blueprint арқылы жасау
1. https://dashboard.render.com → **New → Blueprint** → репозиторийді таңдаңыз.
2. Render `render.yaml`-ды оқып, `sync: false` айнымалыларын сұрайды:

| Сервис | Айнымалы | Мән |
|---|---|---|
| ecopulse-api | `ADMIN_EMAIL` | admin email-і |
| ecopulse-api | `ADMIN_PASSWORD` | күшті құпиясөз (≥8, әріп + сан) |
| ecopulse-api | `CORS_ORIGINS` | әзірге бос қалдырыңыз (3-қадам) |
| ecopulse-web | `API_BASE_URL` | әзірге бос қалдырыңыз (3-қадам) |

Автоматты орнатылатындар: `DATABASE_URL` (дерекқордан), `SECRET_KEY` (кездейсоқ),
`ENVIRONMENT=production`, `PYTHON_VERSION`.

3. **Apply** → Render дерекқорды жасайды, бэкендті жинайды. Бэкенд старты (`backend/start.sh`):
   `alembic upgrade head` → `python -m app.seed` (демо деректер + admin) → `uvicorn`.

## 2. URL-дерді байланыстыру
Деплойдан кейін екі URL пайда болады, мысалы:
- API: `https://ecopulse-api.onrender.com`
- Фронтенд: `https://ecopulse-web.onrender.com`

1. **ecopulse-web → Environment** → `API_BASE_URL = https://ecopulse-api.onrender.com`
   → *Save, rebuild and deploy* (`build.sh` осыдан `config.js` жасайды).
2. **ecopulse-api → Environment** → `CORS_ORIGINS = https://ecopulse-web.onrender.com`
   (слэшсіз; бірнеше болса үтірмен) → *Save* (сервис қайта іске қосылады).

## 3. Тексеру
```bash
curl https://ecopulse-api.onrender.com/api/health
# {"status":"ok","name":"EcoPulse","database":"connected"}

curl -i -X OPTIONS https://ecopulse-api.onrender.com/api/reports \
  -H "Origin: https://ecopulse-web.onrender.com" \
  -H "Access-Control-Request-Method: POST"
# access-control-allow-origin: https://ecopulse-web.onrender.com
```
Браузерде фронтендті ашыңыз:
1. Тіркеліңіз → кіріңіз → хабарлама жіберіңіз (картаны басып орын таңдаңыз).
2. Волонтер профилін жасаңыз → іс-шараға тіркеліңіз.
3. Admin ретінде кіріңіз → хабарламаға волонтер тағайындаңыз, іс-шара құрыңыз, рөл өзгертіңіз.
4. Бэкендті *Manual Deploy → Restart* жасап, деректердің сақталғанын тексеріңіз (PostgreSQL).
5. DevTools → Network: сұраныстарда `Authorization: Bearer …`, жауаптарда `X-Request-ID` бар.

## Environment variables (толық тізім)
| Айнымалы | Қайда | Сипаттама |
|---|---|---|
| `DATABASE_URL` | API | `postgres://`, `postgresql://` немесе `postgresql+psycopg2://` — бәрі қабылданады |
| `SECRET_KEY` | API | JWT қолтаңбасы; production-да ≥32 таңба, әйтпесе сервер іске қосылмайды |
| `ENVIRONMENT` | API | `production` / `development` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | API | токен мерзімі (әдепкі 60) |
| `CORS_ORIGINS` | API | фронтенд домендері, үтірмен |
| `CORS_ORIGIN_REGEX` | API | қосымша, preview домендер үшін |
| `SERVE_FRONTEND` | API | `true` → API фронтендті де береді (бір домен режимі) |
| `ADMIN_EMAIL`, `ADMIN_USERNAME`, `ADMIN_PASSWORD` | API | бастапқы admin (seed) |
| `LOG_LEVEL` | API | `INFO` / `DEBUG` |
| `API_BASE_URL` | Фронтенд (build) | бэкенд URL-і → `config.js` |

## Балама нұсқалар
- **Бір сервис (ең оңай):** тек `ecopulse-api` жеткілікті — ол фронтендті де береді
  (`https://ecopulse-api.onrender.com/`). CORS қажет емес.
- **Фронтенд Netlify / Vercel-де:** Base directory `frontend`, Build command `sh build.sh`,
  Publish directory `.` (Netlify) / Output `.` (Vercel), env `API_BASE_URL`. Бэкендте
  `CORS_ORIGINS`-ке сол доменді қосыңыз.
- **PostgreSQL Neon / Supabase-те:** олардың connection string-ін (`...?sslmode=require`)
  `DATABASE_URL`-ге қойыңыз; `render.yaml`-дағы `databases` бөлімін өшіруге болады.
- **Docker (Railway / Fly.io / VPS):** `docker build -f backend/Dockerfile -t ecopulse .` —
  `PORT`, `DATABASE_URL`, `SECRET_KEY` және т.б. env арқылы беріледі.

## Жиі кездесетін қателер
| Белгі | Себебі | Шешімі |
|---|---|---|
| Console: *blocked by CORS policy* | `CORS_ORIGINS` бос немесе слэшпен/http арқылы жазылған | дәл фронтенд origin-ін жазыңыз (`https://…onrender.com`) |
| Фронтенд «Cannot reach the server» | `API_BASE_URL` қате немесе фронтенд қайта build болмаған | env-ті тексеріп, *Clear cache & deploy* |
| Бэкенд старты: `NoSuchModuleError: postgres` | ескі `postgres://` URL | `config.normalize_database_url` түзетеді (бұл жобада бар) |
| `SECRET_KEY is missing or too weak` | production-да кілт жоқ | `SECRET_KEY` орнатыңыз (Blueprint өзі жасайды) |
| `/api/health` → 503 | дерекқор қолжетімсіз | DB статусын және `DATABASE_URL`-ді тексеріңіз |
| Admin кіре алмайды | `ADMIN_*` seed кезінде берілмеген | env қосып, қайта деплой (seed қайталанбайды, admin-ді қосады) |
