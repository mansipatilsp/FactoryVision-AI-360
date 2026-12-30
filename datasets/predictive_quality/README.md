# Module 4: Predictive Quality Dataset (SECOM)

> **Important Scope Disclaimer:**
> **SECOM** is a **semiconductor manufacturing dataset** (1,567 samples, 590 sensor measurements, heavily imbalanced ~6.6% fail rate with missing values).
> It is used here strictly as a **transferable industrial quality-prediction benchmark** — **NOT** automobile-specific training data.

- **Official Source:** UCI Machine Learning Repository #179 — https://archive.ics.uci.edu/dataset/179/secom
- **License:** CC BY 4.0 (verify on UCI page)
- **Raw files expected:** `secom.data` and `secom_labels.data` inside `datasets/predictive_quality/raw/`.

## Anti-Leakage Preprocessing
1. Split into stratified `train` / `test` sets **before** fitting any imputer, scaler, or feature selector.
2. Drop features with >40% missing values (computed on train only) and zero-variance columns.
3. Impute remaining missing values with train-set medians.
4. Standardize features and select top-K informative measurements on train only.
5. Handle class imbalance using `class_weight="balanced"` / `scale_pos_weight`.

## Workflow
```bash
cd backend && source .venv/bin/activate
pip install -r requirements-ml.txt
python scripts/download_ml_datasets.py --dataset secom
python ml/predictive_quality/train_quality.py
```
Outputs:
- `models/quality_prediction/best_model.joblib`
- `models/quality_prediction/model_meta.json`
- `docs/reports/predictive_quality_eval.json`
