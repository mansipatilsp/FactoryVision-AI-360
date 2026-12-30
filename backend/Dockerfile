# FactoryVision AI 360 — Backend Dockerfile
# Build context must be the repository root (`.`) so docs/reports/ is included.
# Lightweight image: includes FastAPI, SQLAlchemy/PostgreSQL, PyJWT, and tabular ML
# (scikit-learn, xgboost, pandas). Add requirements-cv.txt separately if running YOLO inside Docker.

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app/backend

# Minimal runtime system deps (libgomp1 required by xgboost/sklearn OpenMP)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first for layer caching
COPY backend/requirements.txt backend/requirements-db.txt backend/requirements-auth.txt backend/requirements-ml.txt ./
RUN pip install --upgrade pip && \
    pip install -r requirements.txt -r requirements-db.txt -r requirements-auth.txt -r requirements-ml.txt

# Copy backend code, Alembic migrations, docs reports, dataset metadata, and models dir
COPY backend/ ./
COPY docs/ /app/docs/
COPY datasets/ /app/datasets/
COPY models/ /app/models/

RUN chmod +x /app/backend/entrypoint.sh && \
    mkdir -p /app/backend/storage/detections /app/backend/storage/defects /app/backend/storage/assembly /app/backend/storage/ml /app/backend/storage/sensors && \
    useradd --create-home --shell /bin/sh appuser && \
    chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/api/health || exit 1

ENTRYPOINT ["/app/backend/entrypoint.sh"]
