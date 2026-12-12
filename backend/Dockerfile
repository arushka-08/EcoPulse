# Бэкендті Docker арқылы деплойлау (Railway / Fly.io / Render Docker / кез келген VPS).
# Репозиторий түбірінен жинаңыз, сонда frontend те бірге кіреді:
#   docker build -f backend/Dockerfile -t ecopulse .
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ /app/backend/
COPY frontend/ /app/frontend/
RUN chmod +x start.sh && useradd -m appuser
USER appuser
EXPOSE 8000
CMD ["./start.sh"]
