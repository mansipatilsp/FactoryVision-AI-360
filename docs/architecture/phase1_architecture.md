# FactoryVision AI 360 — System Architecture (Phase 1 Baseline)

This document defines the modular architecture for FactoryVision AI 360, tuned for a **MacBook Air M4 (8 GB RAM)**.

```mermaid
flowchart TB
    subgraph Input["Input Layer"]
        CAM["MacBook Webcam (OpenCV, Phase 2)"]
        UPL["Uploaded Images (Phase 2–3)"]
        DS["Public Industrial Datasets (Phases 2–4)"]
        SIM["Synthetic Sensor Simulator (Phase 4–5)"]
    end

    subgraph Frontend["Frontend — React 18 + Vite + TypeScript + Tailwind"]
        UI["Phase 1: Foundation Console (Active)"]
        DASH["Phase 6: 13-Page Industrial Dashboard"]
    end

    subgraph Backend["Backend — FastAPI + Pydantic (Port 8000)"]
        API["REST API Layer (/api)"]
        HEALTH["Phase 1: /api/health & /api/system/status"]
        SVC["Phase 2–5: Modular AI & Business Services"]
    end

    subgraph AI["AI / ML Layer (Loaded Lazily for 8 GB RAM)"]
        M1["M1: Component Recognition (YOLO, Phase 2)"]
        M2["M2: Assembly Verification (Rules + YOLO, Phase 3)"]
        M3["M3: Visual Defect Detection (MVTec / KolektorSDD, Phase 3)"]
        M4["M4: Predictive Quality (SECOM Benchmark, Phase 4)"]
        M5["M5: Predictive Maintenance (AI4I 2020, Phase 4)"]
        M6["M6: Production Intelligence (Phase 6)"]
    end

    subgraph Storage["Storage Layer"]
        PG["PostgreSQL + SQLAlchemy + Alembic (Phase 5)"]
        FILES["Local Image & Model Storage (models/, datasets/)"]
    end

    Input --> API
    UI <-->|"Axios (/api proxy)"| HEALTH
    DASH <-->|"REST + JWT (Phase 7)"| API
    API --> SVC
    SVC --> AI
    SVC --> PG
    AI --> FILES
```

## Design Principles

1. **Strict Separation of Concerns**: Frontend (`frontend/`), API (`backend/app/`), ML pipelines (`backend/ml/`), datasets (`datasets/`), and trained weights (`models/`) live in separate top-level modules.
2. **8 GB RAM Discipline**: No heavy ML weights are imported or loaded in Phase 1. Future CV/ML modules use lazy single-model loading and `<= 640px` inference resolution.
3. **Data Integrity & Transparency**:
   - MVTec AD, MVTec AD 2, and KolektorSDD are general industrial surface benchmarks.
   - SECOM is a semiconductor manufacturing benchmark used for transferable quality-risk modeling.
   - Synthetic sensor readings are always clearly labeled as simulated.
4. **Independent Verification**: Every phase is tested end-to-end before proceeding to the next.
