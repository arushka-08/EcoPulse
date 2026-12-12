#!/bin/bash
# 1) PostgreSQL:  docker compose up -d
# 2) cp .env.example .env
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m app.seed
uvicorn main:app --reload
