"""Баптаулар: барлығы environment variable арқылы беріледі (.env файлынан оқылады).

Локалда .env файлы қолданылады, ал деплойда (Render / Railway / т.б.) айнымалылар
хостинг панелінде орнатылады. Кодта ешқандай құпия жазылмайды.
"""
import os

from dotenv import load_dotenv

load_dotenv()  # .env файлын оқиды (болса)

# ---------- Орта ----------
# development | production. production-да әлсіз SECRET_KEY-мен сервер іске қосылмайды.
ENVIRONMENT = os.getenv("ENVIRONMENT", "development").strip().lower()
IS_PRODUCTION = ENVIRONMENT == "production"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()


def normalize_database_url(url: str) -> str:
    """Хостингтер беретін URL-ді SQLAlchemy форматына келтіреді.

    Render/Neon: postgresql://...  -> postgresql+psycopg2://...
    Heroku/Railway (ескі): postgres://... -> postgresql+psycopg2://...
    (SQLAlchemy 2.x 'postgres://' схемасын танымайды -> деплойда құлайтын баг.)
    """
    url = url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]
    return url


DATABASE_URL = normalize_database_url(os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://ecopulse:ecopulse@localhost:5432/ecopulse",
))

# ---------- JWT / қауіпсіздік ----------
# ӨНДІРІСТЕ міндетті түрде ауыстырыңыз:
#   python -c "import secrets; print(secrets.token_hex(32))"
DEFAULT_SECRET = "dev-only-secret-change-me-before-deploying-0123456789"
SECRET_KEY = os.getenv("SECRET_KEY", DEFAULT_SECRET)
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
BCRYPT_ROUNDS = int(os.getenv("BCRYPT_ROUNDS", "12"))  # тесттерде төмен қойылады

if IS_PRODUCTION and (SECRET_KEY in (DEFAULT_SECRET, "change-me-to-a-long-random-string")
                      or len(SECRET_KEY) < 32):
    raise RuntimeError(
        "SECRET_KEY is missing or too weak for production. "
        "Set a random value of at least 32 characters.")


# ---------- CORS (фронтенд басқа доменде болғанда) ----------
def _split(value: str) -> list[str]:
    return [v.strip().rstrip("/") for v in value.split(",") if v.strip()]


# Мысалы: CORS_ORIGINS=https://ecopulse-web.onrender.com,http://localhost:5500
CORS_ORIGINS = _split(os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5500,http://127.0.0.1:5500,"
    "http://localhost:8000,http://127.0.0.1:8000,"
    "http://localhost:3000,http://127.0.0.1:3000",
))
# Қосымша: preview домендер үшін regex (мысалы ^https://ecopulse-.*\.vercel\.app$)
CORS_ORIGIN_REGEX = os.getenv("CORS_ORIGIN_REGEX") or None

# FastAPI фронтендті өзі де бере алады (бір доменде деплой). Бөлек деплойда өшіруге болады.
SERVE_FRONTEND = os.getenv("SERVE_FRONTEND", "true").strip().lower() in ("1", "true", "yes")

# ---------- Бастапқы әкімші (python -m app.seed арқылы жасалады) ----------
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")
