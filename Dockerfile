# Root-level Dockerfile: builds the backend API image.
# docker-compose.yml is the recommended way to run the full stack
# (frontend + backend); this file exists standalone per the project spec
# and is what docker-compose's `backend` service builds from.
FROM python:3.12-slim

WORKDIR /app/backend

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .
COPY certificates/ /app/certificates/
COPY scripts/ /app/scripts/

RUN mkdir -p /app/storage/original /app/storage/signed /app/storage/temp

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

ENV STORAGE_ROOT=/app/storage
ENV DEV_CERT_PATH=/app/certificates/development-cert.pem
ENV DEV_KEY_PATH=/app/certificates/development-key.pem
ENV DATABASE_URL=sqlite:////app/storage/app.db

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
