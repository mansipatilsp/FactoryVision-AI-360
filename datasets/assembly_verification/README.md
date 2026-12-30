# Module 2: Custom Automotive Assembly Verification Dataset

This directory stores custom automotive assembly images collected for verifying component presence, exact counts, and unexpected parts.

## Expected Directory Layout

```text
datasets/assembly_verification/
├── configs/             # Optional exported JSON rule presets
├── normal/              # Complete, correctly assembled configurations
├── missing_part/        # Intentionally missing fastener / gear / bracket
├── extra_part/          # Contains unexpected or duplicate component
└── wrong_count/         # Altered quantity vs. assembly specification
```

## Notes
- Original project dataset captured using the MacBook Air webcam under varied lighting and camera angles.
- Combine detections from Module 1 (YOLO) with the configurable rule engine in `backend/app/services/assembly_engine.py`.
- Raw images are gitignored.
