#!/bin/sh
set -e

echo "Running Alembic database migrations..."
alembic upgrade head

echo "Seeding initial simulated demo data (idempotent)..."
python scripts/seed_db.py

echo "Starting FastAPI via Uvicorn..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${BACKEND_PORT:-8000}"
