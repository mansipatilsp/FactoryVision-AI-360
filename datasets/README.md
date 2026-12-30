# FactoryVision AI 360 — Dataset Strategy & Management

This directory stores local datasets used across the six AI modules. **Raw dataset files are excluded from Git** (see root `.gitignore`).

Before downloading any dataset, run the environment check script to verify available RAM and disk space:

```bash
python backend/scripts/check_env.py
```

## Directory Registry

| Directory | Module | Primary Sources | Scope & Important Disclaimers | License Check | Phase |
|---|---|---|---|---|---|
| `component_recognition/` | Module 1: AI Component Recognition | [Roboflow Universe](https://universe.roboflow.com/) + Custom MacBook webcam images | Nuts, bolts, screws, gears, engine components. Exported in YOLO format with `train/val/test` splits. | Verify per Roboflow project before use | Phase 2 |
| `assembly_verification/` | Module 2: Intelligent Assembly Verification | Custom MacBook webcam images (normal & altered assemblies) | Automotive-specific assembly configurations, missing/extra/incorrect component counts. | Original project dataset | Phase 3 |
| `defect_detection/` | Module 3: Visual Defect Detection | [MVTec AD](https://www.mvtec.com/company/research/datasets/mvtec-ad), [MVTec AD 2](https://www.mvtec.com/company/research/datasets/mvtec-ad-2), [KolektorSDD](https://www.vicos.si/resources/kolektorsdd/) + custom samples | General industrial surface defect/anomaly benchmarks. **Not exclusively automotive datasets.** | Academic / non-commercial terms apply — verify on official pages | Phase 3 |
| `predictive_quality/` | Module 4: Predictive Quality Analytics | [SECOM Manufacturing Dataset (UCI #179)](https://archive.ics.uci.edu/dataset/179/secom) | **Semiconductor manufacturing benchmark**, used as a transferable industrial quality-risk benchmark — **not** automobile-specific training data. | UCI CC BY 4.0 (verify on UCI page) | Phase 4 |
| `predictive_maintenance/` | Module 5: Predictive Maintenance | [AI4I 2020 Predictive Maintenance Dataset (UCI #601)](https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset) | Air/process temp, rotational speed, torque, tool wear, failure labels (10,000 rows). Note: AI4I 2020 itself is a published synthetic industrial dataset reflecting real predictive maintenance behavior. | UCI CC BY 4.0 (verify on UCI page) | Phase 4 |
| `synthetic_sensor_data/` | Monitoring / Demo / Alerting | Project Python sensor simulator | **Simulated readings only** (temp, vibration, RPM, torque, load, pressure, hours, speed). Never presented as real factory measurements. | Internal project code | Phase 4–5 |
| `defect_detection/kolektorsdd2/` | Module 3 (Cross-Dataset Benchmark) | [KolektorSDD2 (ViCoS Lab)](https://www.vicos.si/resources/kolektorsdd2/) | **3,335 real surface-defect images** (official train/test split). General industrial benchmark — **not automotive-specific**. | CC BY-NC-SA 4.0 | Benchmarked |
| `predictive_quality/steel_plates_raw/` | Module 4 (Multi-Class Faults) | [Steel Plates Faults (UCI #198)](https://archive.ics.uci.edu/dataset/198/steel+plates+faults) | **1,941 steel fault rows, 27 features, 7 superficial defect classes**. Transferable industrial benchmark. | CC BY 4.0 | Benchmarked |
| `predictive_maintenance/hydraulic_raw/` | Module 5 (Real Multi-Sensor Rig) | [Hydraulic Systems (UCI #447)](https://archive.ics.uci.edu/dataset/447/condition+monitoring+of+hydraulic+systems) | **2,205 60s test-rig load cycles, 17 multi-rate sensors** (incl. vibration/pressure/temp). Controlled lab rig — not live factory fleet. | CC BY 4.0 | Benchmarked |

## Data Integrity Rules

1. Preserve original raw downloads in a `raw/` subdirectory and write cleaned/split outputs to `processed/`.
2. Maintain strict `train/` / `val/` / `test/` separation before scaling, imputation, oversampling, or feature selection to prevent data leakage.
3. Document every preprocessing decision, class mapping, and train/val/test ratio in each dataset folder's `README.md`.
4. Record genuine evaluation metrics only (never fabricate accuracy, precision, recall, F1, ROC-AUC, or mAP values).
5. Keep trained model weights in the top-level `models/` directory, separated from code and datasets.

## Separate Script Pipeline (Section 11G)

| Stage | Scripts |
|---|---|
| **Environment Check** | `backend/scripts/check_env.py` |
| **Download / Capture** | `backend/scripts/download_ml_datasets.py`, `backend/scripts/capture_custom_images.py`, `backend/scripts/sensor_simulator.py` |
| **Validation** | `backend/scripts/validate_yolo_dataset.py`, `backend/scripts/prepare_defect_dataset.py` |
| **EDA** | `backend/scripts/eda_ml_datasets.py` |
| **Preprocessing** | `backend/scripts/preprocess_ml_datasets.py` |
| **Training** | `backend/ml/component_recognition/train_yolo.py`, `backend/ml/defect_detection/train_anomaly_baseline.py`, `backend/ml/predictive_maintenance/train_maintenance.py`, `backend/ml/predictive_quality/train_quality.py` |
| **Evaluation** | `backend/ml/component_recognition/evaluate_yolo.py`, `backend/ml/defect_detection/evaluate_defect.py`, `docs/reports/*.json` |
| **Inference** | `backend/ml/component_recognition/detector.py`, `backend/ml/defect_detection/inspector.py`, `backend/ml/training/registry.py` |
