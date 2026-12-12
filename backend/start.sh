#!/bin/sh
# Деплойдағы старт командасы (Render / Railway / Docker):
#  1) migration-дар -> PostgreSQL кестелері   2) демо деректер + admin (қайталанбайды)   3) сервер
set -e
alembic upgrade head
python -m app.seed
exec uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --forwarded-allow-ips="*"
