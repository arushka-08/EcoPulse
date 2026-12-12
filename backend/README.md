# EcoPulse API (FastAPI + PostgreSQL)

Assignment 6: PostgreSQL (SQLAlchemy + Alembic). **Assignment 8:** фронтенд интеграциясы және деплой (түбірдегі README.md, DEPLOYMENT.md). **Assignment 7:** JWT аутентификация (register/login),
қорғалған endpoint-тер, рөлдер (user/admin) және resource ownership бойынша авторизация.

## Құрылым (backend/ ішінде; frontend бір деңгей жоғарыда: ../frontend)
```
main.py                  # app, router қосу, қате өңдегіш, статика
alembic.ini, alembic/    # migration-дар (versions/0001_initial_schema.py)
app/
  config.py              # DATABASE_URL (environment variable)
  database.py            # engine, SessionLocal, Base, get_db dependency
  models.py              # SQLAlchemy модельдері (кестелер, FK, constraint)
  schemas.py             # Pydantic схемалары (валидация)
  exceptions.py          # NotFound(404) / Conflict(409) / BusinessRule(422)
  routers/               # тек HTTP қабаты
  services/              # бизнес-логика (Session алады)
  seed.py                # демо іс-шаралар
tests/test_api.py        # pytest (SQLite in-memory)
```

## Дерекқор схемасы
| Кесте | Негізгі өрістер | Байланыс |
|---|---|---|
| volunteers | id PK, email UNIQUE, name, city, country, skills | 1 — N reports; N — N events |
| reports | id PK, status, category, lat/lng, **assigned_volunteer_id FK** -> volunteers (ON DELETE SET NULL) | N — 1 volunteer |
| events | id PK, event_date, capacity (CHECK >= 1) | N — N volunteers |
| registrations | **(event_id, volunteer_id) composite PK**, FK -> events/volunteers (ON DELETE CASCADE) | байланыс кестесі |

CHECK constraint-тар: report status/category мәндері, lat/lng диапазоны, lat+lng қатар болуы, capacity >= 1.

## Іске қосу
```bash
# 1) PostgreSQL (Docker арқылы)
docker compose up -d

# 2) Environment
cp .env.example .env          # DATABASE_URL осында

# 3) Орта және тәуелділіктер
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 4) Схеманы migration арқылы жасау + демо іс-шаралар
alembic upgrade head
python -m app.seed

# 5) Серверді қосу
uvicorn main:app --reload
```
Сайт: http://127.0.0.1:8000  |  Swagger: http://127.0.0.1:8000/docs

PostgreSQL өзіңізде бар болса, `.env` ішіндегі `DATABASE_URL`-ді өзгертіңіз:
`postgresql+psycopg2://USER:PASSWORD@HOST:5432/DBNAME`

## Аутентификация және авторизация

**Қауіпсіздік:** құпиясөз bcrypt хэшімен сақталады (plain text жоқ); JWT (HS256, `sub` = user id, `exp`);
`SECRET_KEY` тек `.env`-те; рөл тіркелуде клиенттен алынбайды (әрқашан `user`); login қатесі бірдей
хабарлама береді (бар/жоқ логинді білдірмейді). Админ `python -m app.seed` арқылы `.env`-тегі `ADMIN_*` бойынша жасалады.

**Auth endpoint-тер**
| Endpoint | Сипаттама | Кодтар |
|---|---|---|
| `POST /auth/register` | JSON: email, username, password (>=8, әріп+сан) | 201, 409 (email/username бар), 422 |
| `POST /auth/login` | form-data: `username` (username НЕМЕСЕ email), `password` -> `{access_token, token_type}` | 200, 401, 403 (өшірілген аккаунт) |
| `GET /auth/me` | ағымдағы user (`Authorization: Bearer <token>`) | 200, 401 |

Swagger (`/docs`) -> **Authorize** батырмасы: username + password енгізсеңіз токен автоматты қосылады.
Reusable dependency-лер: `app/dependencies.py` (`get_current_user`, `require_admin`), ережелер: `app/permissions.py`.

**Рұқсаттар матрицасы**
| Әрекет | Анонимді | User | Admin |
|---|---|---|---|
| GET reports / events / stats / health | ✅ | ✅ | ✅ |
| POST report | 401 | ✅ (иесі болады) | ✅ |
| PATCH/DELETE report | 401 | тек өзінікін | кез келгенін |
| assign / reopen report | 401 | 403 | ✅ |
| resolve report | 401 | тағайындалған волонтер ретінде | ✅ |
| volunteers (GET) | 401 | ✅ | ✅ |
| POST volunteer (өз профилі, 1 user = 1 профиль) | 401 | ✅ | ✅ |
| PATCH/DELETE volunteer | 401 | тек өзінікін | кез келгенін |
| POST/PATCH/DELETE event | 401 | 403 | ✅ |
| event-ке тіркелу / бас тарту | 401 | тек өз профилімен | кез келгенін |
| GET /api/users, PATCH /api/users/{id}/role | 401 | 403 | ✅ |

HTTP кодтар: **401** - токен жоқ/жарамсыз/мерзімі өткен; **403** - рұқсат жоқ; **409** - дубль.

## Alembic командалары
```bash
alembic upgrade head                      # схеманы жасау / жаңарту
alembic downgrade base                    # барлығын кері қайтару
alembic revision --autogenerate -m "msg"  # модель өзгерсе жаңа migration
alembic current                           # қазіргі нұсқа
```

## Эндпоинттер
| Ресурс | Эндпоинттер |
|---|---|
| Volunteers | GET (city, country, q, skip, limit), GET /{id}, POST, PATCH /{id}, DELETE /{id} |
| Reports | GET (status, category, city, q, skip, limit), GET /{id}, POST, PATCH /{id}, DELETE /{id}, POST /{id}/assign, PATCH /{id}/resolve, PATCH /{id}/reopen |
| Events | GET (city, country, q, upcoming_only, available_only), GET /{id}, POST, PATCH /{id}, DELETE /{id}, GET /{id}/volunteers, POST /{id}/registrations, DELETE /{id}/registrations/{volunteer_id} |
| Auth | POST /auth/register, POST /auth/login, GET /auth/me |
| Users (admin) | GET /api/users, PATCH /api/users/{id}/role |
| Volunteers (+) | GET /api/volunteers/me |
| System | GET /api/health (DB тексереді), GET /api/stats |

## Бизнес-ережелер және тұтастық
- Email бірегей (DB UNIQUE + service тексеруі) -> 409
- Report: тек Open тағайындалады; волонтер сол қаладан болуы керек (422); бір волонтерде ең көбі 3 белсенді report (409)
- Іс-шара: дубль тіркеу жоқ (composite PK), сыйымдылық толса 409, өткен күнге тіркеу/жасау 422
- Волонтерді өшіру: белсенді report болса 409; әйтпесе report-тағы FK NULL болады, тіркеулер cascade өшеді
- Іс-шараны өшіру: тіркелген волонтер болса 409; capacity тіркелгендер санынан кем болмайды
- Race condition-нан қорғау: тағайындау/тіркеу кезінде `SELECT ... FOR UPDATE` (with_for_update)
- Әр сұранысқа бір SQLAlchemy session (`Depends(get_db)`), service commit жасайды, қатеде rollback

## Swagger-де тексеру сценарийі (/docs)
1. `POST /api/volunteers` {"name":"Aidar","email":"a@x.com","country":"Kazakhstan","city":"Almaty"} -> **201**
2. Сол сұраныс қайта -> **409**; `{"name":"A"}` -> **422**
3. `GET /api/volunteers/999` -> **404**
4. `POST /api/reports` (category "Waste", city "Almaty") -> **201**, status "Open"
5. `PATCH /api/reports/1/resolve` -> **409**; `POST /api/reports/1/assign` {"volunteer_id":1} -> **200**
6. Қайта assign -> **409**; volunteer_id=999 -> **404**; басқа қаладағы волонтер -> **422**
7. `DELETE /api/volunteers/1` -> **409**; `PATCH /resolve` -> **200**; енді `DELETE` -> **200**
8. `POST /api/events/1/registrations` {"volunteer_id":2} -> **201**; қайта -> **409**
9. Сыйымдылығы 1 іс-шара жасап, 2-ші волонтерді тіркеу -> **409**; өткен күнмен event -> **422**
10. **Серверді тоқтатып қайта қосыңыз** -> `GET /api/volunteers` деректер сақталған
11. `GET /api/stats` -> **200**

Тесттер: `tests/test_auth.py` (register/login/JWT/хэш), `tests/test_permissions.py` (401/403, рөлдер, ownership), `tests/test_api.py` (бизнес-логика).

pytest: `pip install -r requirements-dev.txt && pytest`
