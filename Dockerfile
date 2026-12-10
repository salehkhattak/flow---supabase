# Multi-stage build for FLOW — AI Engineering Workflow Orchestration
FROM node:20-alpine AS frontend-builder

WORKDIR /app/frontend-v2
COPY frontend-v2/package*.json ./
RUN npm ci
COPY frontend-v2/ ./
# Vite outputs to ../backend/static (/app/backend/static)
RUN mkdir -p /app/backend/static && npm run build

FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./
COPY --from=frontend-builder /app/backend/static ./static

RUN mkdir -p /app/logs

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
