FROM python:3.12-slim

WORKDIR /app

# System deps needed by PyMuPDF/cryptography wheels and healthchecks.
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Storage/certificates live one level up in the real project layout;
# docker-compose mounts them there. Create local fallbacks so the image
# also works standalone.
RUN mkdir -p /app/../storage/original /app/../storage/signed /app/../storage/temp /app/../certificates

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
