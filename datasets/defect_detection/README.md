# Module 3: Visual Defect Detection Datasets

> **Important Scope Disclaimer:**
> **MVTec AD**, **MVTec AD 2**, and **KolektorSDD** are **general industrial inspection datasets**. They are **NOT** exclusively automobile datasets. Use them as reproducible industrial anomaly/surface-defect benchmarks alongside your custom MacBook webcam automotive component images.

## Official Sources & Licenses
1. **MVTec AD** — https://www.mvtec.com/company/research/datasets/mvtec-ad *(check academic/non-commercial license terms before redistribution)*
2. **MVTec AD 2** — https://www.mvtec.com/company/research/datasets/mvtec-ad-2 *(check license terms & storage size before downloading)*
3. **KolektorSDD** — https://www.vicos.si/resources/kolektorsdd/ *(surface defect dataset for electronic commutators)*
4. **Custom Automotive Samples** — MacBook Air webcam images of normal vs. intentionally scratched/dented/altered parts.

## Expected Directory Layout

```text
datasets/defect_detection/
├── mvtec_ad/<category>/         # e.g. screw/, metal_nut/, grid/
│   ├── train/good/              # Normal samples only
│   └── test/
│       ├── good/
│       └── <defect_type>/
├── kolektorsdd/
└── custom_automotive/
    ├── train/good/
    └── test/{good,defective}/
```

## Lightweight Workflow (8 GB RAM Friendly)

1. **Check free RAM & disk before downloading:**
   ```bash
   python backend/scripts/check_env.py
   ```
2. **Inspect dataset splits & check for train/test leakage:**
   ```bash
   python backend/scripts/prepare_defect_dataset.py --root datasets/defect_detection/mvtec_ad/metal_nut
   ```
3. **Train the lightweight normal-reference anomaly baseline (no GPU needed):**
   ```bash
   python backend/ml/defect_detection/train_anomaly_baseline.py \
     --normal-dir datasets/defect_detection/mvtec_ad/metal_nut/train/good \
     --dataset-label "MVTec AD / metal_nut"
   ```
   Saves `models/defect_detection/reference_baseline.npz` and `.meta.json`.
   *(Alternatively, if you annotate scratch/dent bounding boxes in YOLO format, save trained YOLO defect weights to `models/defect_detection/best.pt`.)*
4. **Evaluate on held-out test split (real metrics only):**
   ```bash
   python backend/ml/defect_detection/evaluate_defect.py \
     --test-root datasets/defect_detection/mvtec_ad/metal_nut/test
   ```
   Saves genuine `accuracy`, `precision`, `recall`, `f1`, `roc_auc`, and `confusion_matrix` to `docs/reports/defect_detection_eval.json`.
