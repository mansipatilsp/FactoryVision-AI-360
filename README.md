# FactoryVision AI 360

**v1.0 — AI-Powered Automobile Manufacturing Intelligence Platform**

Combines Computer Vision (YOLO + OpenCV), Predictive Machine Learning, Full-Stack Engineering (FastAPI + SQLAlchemy/PostgreSQL + React/TypeScript/Recharts), JWT Authentication & RBAC, and an interactive **3D Digital Twin** — optimized for **MacBook Air M4 (8 GB RAM)**.

---

## Verified Benchmark Results (Real Held-Out Test Splits — Zero Fabrication)

| Module | Dataset | Domain Scope | Best Model | Primary | Secondary | Report |
|---|---|---|---|---|---|---|
| **M5** Maintenance | AI4I 2020 (UCI #601) | Published synthetic milling benchmark | XGBoost | F1 `0.7190` | ROC-AUC `0.9771` | `docs/reports/predictive_maintenance_eval.json` |
| **M4** Quality | SECOM (UCI #179) | Real semiconductor fab *(transferable, NOT auto)* | Logistic Regression | F1 `0.2407` | ROC-AUC `0.7497` | `docs/reports/predictive_quality_eval.json` |
| **M3** Defects | KolektorSDD (ViCoS) | General industrial cracks (group split) | Patch/Grad LR | F1 `0.7097` | ROC-AUC `0.8903` | `docs/reports/defect_detection_comparison.json` |
| **M3** Defects | KolektorSDD2 (ViCoS) | General industrial (`3,335` imgs) | Patch/Grad RF | F1 `0.7488` | ROC-AUC `0.9112` | `docs/reports/kolektorsdd2_eval.json` |
| **M4** Multi-Class | Steel Plates Faults (UCI #198) | Real 7-class steel defects | Random Forest | Macro-F1 `0.8195` | Acc `0.7969` | `docs/reports/steel_plates_eval.json` |
| **M5** Multi-Sensor | Hydraulic Systems (UCI #447) | Real 17-sensor lab rig (4 faults) | RF / LR | Avg Macro-F1 `0.9851` | Avg Acc `0.9876` | `docs/reports/hydraulic_systems_eval.json` |
| **M1** Components | Roboflow + MacBook webcam | Automotive parts *(custom)* | YOLO (`yolo11n`) | *Run on Mac* | *Run on Mac* | `evaluate_yolo.py` |

*(Naive global pixel-mean baseline on KolektorSDD scored `F1=0.0000`, `ROC-AUC=0.5648` despite `80.8%` accuracy — documented honestly alongside the patch/gradient improvement.)*

---

## Development Roadmap — All 7 Phases Complete

- [x] **Phase 1: Foundation** — Folder tree, env check, FastAPI health & telemetry, React + Vite + Tailwind.
- [x] **Phase 2: Computer Vision** — MacBook webcam capture, live OpenCV + YOLO script, Roboflow validator, training/eval scripts, component recognition API & UI.
- [x] **Phase 3: Assembly & Defect Inspection** — Configurable PASS/FAIL assembly rule engine, KolektorSDD / KolektorSDD2 benchmarks, anomaly baseline & patch/gradient classifier, live webcam defect UI.
- [x] **Phase 4: Predictive Machine Learning** — AI4I 2020, SECOM, Steel Plates Faults, Hydraulic Systems, standalone EDA & anti-leakage preprocessing scripts, synthetic sensor simulator.
- [x] **Phase 5: Backend & Database** — 14 SQLAlchemy ORM models, Alembic migration (`0001_initial_schema`), ER diagram (`docs/database/er_diagram.md`), idempotent seed script, PostgreSQL + SQLite support.
- [x] **Phase 6: Dashboard & 3D Digital Twin** — Recharts Production Intelligence dashboard, Model Performance registry, JSON report export, interactive drag-to-orbit 3D Digital Twin assembly line with weld sparks & defect rework spur.
- [x] **Phase 7: Auth, RBAC & Final Polish** — `hashlib.scrypt` password hashing, HS256 JWT (`PyJWT`), RBAC (`admin`/`engineer`), Login/Register modal, session persistence, full pytest & production build verification.

---

## Quick Start (macOS — Apple Silicon M4)

### 1. Backend
```bash
cd FactoryVision-AI-360/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-db.txt -r requirements-auth.txt
pip install -r requirements-ml.txt
alembic upgrade head
python scripts/seed_db.py
pytest -v
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend
```bash
cd FactoryVision-AI-360/frontend
npm install
npm run dev
```
Open `http://127.0.0.1:5173`. API docs: `http://127.0.0.1:8000/docs`.

### 3. Optional: PostgreSQL via Docker
```bash
docker compose up -d postgres
export DATABASE_URL="postgresql+psycopg://factoryvision:factoryvision_dev@localhost:5432/factoryvision_db"
export SECRET_KEY="$(openssl rand -hex 32)"
cd backend && alembic upgrade head && python scripts/seed_db.py
```

### 4. Optional: Live MacBook Camera + OpenCV + YOLO
```bash
cd backend
source .venv/bin/activate
pip install -r requirements-cv.txt
pip uninstall -y opencv-python-headless && pip install opencv-python
python scripts/live_cam_yolo.py --allow-coco-fallback
```

---

## Architecture & Security Highlights
- **Architecture diagram**: `docs/architecture/phase1_architecture.md`
- **Database ER diagram**: `docs/database/er_diagram.md`
- **Dataset strategy & disclaimers**: `datasets/README.md`
- **Security**: No hardcoded secrets (`SECRET_KEY` via env with ephemeral dev fallback), scrypt salted hashing, constant-time verification, strict upload MIME/size validation, path-traversal protection on image routes, least-privilege default role (`engineer`).
