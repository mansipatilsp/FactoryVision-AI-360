# Module 5: Predictive Maintenance Dataset (AI4I 2020)

- **Official Source:** UCI Machine Learning Repository #601 — https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset
- **License:** CC BY 4.0 (verify on UCI page)
- **Important Note:** AI4I 2020 is a published **synthetic industrial predictive maintenance dataset** (10,000 rows) modeling realistic milling-machine failure modes (`TWF`, `HDF`, `PWF`, `OSF`, `RNF`).

## Features Used (Leakage-Free)
- `Type` (Low / Medium / High quality variant, encoded numerically)
- `Air temperature [K]`
- `Process temperature [K]`
- `Rotational speed [rpm]`
- `Torque [Nm]`
- `Tool wear [min]`

*(Columns `UDI`, `Product ID`, and individual failure mode flags `TWF`, `HDF`, `PWF`, `OSF`, `RNF` are **dropped** from inputs to prevent direct target leakage.)*

## Workflow
```bash
cd backend && source .venv/bin/activate
pip install -r requirements-ml.txt
python scripts/download_ml_datasets.py --dataset ai4i
python ml/predictive_maintenance/train_maintenance.py
```
Outputs:
- `models/predictive_maintenance/best_model.joblib`
- `models/predictive_maintenance/model_meta.json`
- `docs/reports/predictive_maintenance_eval.json`
