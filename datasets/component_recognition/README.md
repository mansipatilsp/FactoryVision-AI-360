# Module 1: Component Recognition Dataset (YOLO Format)

This folder holds automotive component detection datasets exported in **YOLO format** from:
1. [Roboflow Universe](https://universe.roboflow.com/) (verify license & annotation quality per project).
2. Custom MacBook Air webcam images captured via `backend/scripts/capture_custom_images.py`.

## Expected Directory Layout

```text
datasets/component_recognition/
├── custom_raw/          # Unannotated webcam captures grouped by class
│   ├── nut/
│   ├── bolt/
│   ├── screw/
│   ├── gear/
│   └── engine_part/
└── yolo_dataset/        # Exported from Roboflow in YOLOv8 / YOLO11 format
    ├── data.yaml
    ├── train/
    │   ├── images/
    │   └── labels/
    ├── valid/           # (or val/)
    │   ├── images/
    │   └── labels/
    └── test/
        ├── images/
        └── labels/
```

## Workflow

1. **Capture custom images (macOS webcam):**
   ```bash
   cd backend && source .venv/bin/activate
   python scripts/capture_custom_images.py
   ```
2. **Annotate & split on Roboflow:**
   - Upload `custom_raw/` (and optional public automotive datasets) to a Roboflow project.
   - Draw bounding boxes for classes such as `nut`, `bolt`, `screw`, `gear`, `washer`, `engine_part`.
   - Use **70% train / 20% valid / 10% test** split.
   - Export as **YOLOv8 / YOLO11 PyTorch** format into `datasets/component_recognition/yolo_dataset/`.
3. **Validate dataset integrity & check for train/val/test leakage:**
   ```bash
   python scripts/validate_yolo_dataset.py --data datasets/component_recognition/yolo_dataset/data.yaml
   ```
4. **Train lightweight YOLO:**
   ```bash
   python ml/component_recognition/train_yolo.py --data datasets/component_recognition/yolo_dataset/data.yaml --epochs 50 --imgsz 640 --batch 8
   ```
5. **Evaluate on held-out test split:**
   ```bash
   python ml/component_recognition/evaluate_yolo.py --weights models/component_detection/best.pt --data datasets/component_recognition/yolo_dataset/data.yaml
   ```

## Integrity Notes
- Raw images and `.pt` weights are gitignored.
- Do not mix identical images across `train`, `valid`, and `test` splits.
- Record genuine precision, recall, mAP50, and mAP50-95 only.
