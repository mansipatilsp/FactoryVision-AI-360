"""Validate a YOLO object-detection dataset for integrity and split leakage.

Checks:
1. `data.yaml` exists and defines `names` and split paths (`train`, `val`/`valid`, optional `test`).
2. Images and label `.txt` files pair properly.
3. Bounding boxes have 5 fields (`class_id x_center y_center width height`), valid class IDs,
   and normalized coordinates in [0.0, 1.0].
4. Exact duplicate image hashes across splits (train/val/test data leakage detection).
"""

import argparse
import hashlib
from pathlib import Path
import sys
from typing import Dict, List, Set, Tuple

import yaml

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _resolve_split_dir(yaml_path: Path, raw_entry: object) -> Path | None:
    if not raw_entry:
        return None
    p = Path(str(raw_entry))
    if p.is_absolute():
        return p
    return (yaml_path.parent / p).resolve()


def _validate_split(
    split_name: str, images_dir: Path, num_classes: int
) -> Tuple[Dict[str, int], Set[str], List[str]]:
    errors: List[str] = []
    hashes: Set[str] = set()
    class_counts: Dict[str, int] = {}

    if not images_dir.is_dir():
        errors.append(f"[{split_name}] Images directory not found: {images_dir}")
        return class_counts, hashes, errors

    labels_dir = images_dir.parent / "labels"
    images = sorted(p for p in images_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS)
    if not images:
        errors.append(f"[{split_name}] No image files found in {images_dir}")
        return class_counts, hashes, errors

    missing_labels = 0
    invalid_lines = 0

    for img in images:
        hashes.add(_sha256_file(img))
        label_file = labels_dir / f"{img.stem}.txt"
        if not label_file.is_file():
            missing_labels += 1
            continue

        for line_no, raw in enumerate(label_file.read_text(encoding="utf-8").splitlines(), start=1):
            stripped = raw.strip()
            if not stripped:
                continue
            parts = stripped.split()
            if len(parts) != 5:
                invalid_lines += 1
                errors.append(f"[{split_name}] {label_file.name}:{line_no} expected 5 values, got {len(parts)}")
                continue
            try:
                cls_id = int(parts[0])
                coords = [float(v) for v in parts[1:]]
            except ValueError:
                invalid_lines += 1
                errors.append(f"[{split_name}] {label_file.name}:{line_no} non-numeric label values")
                continue

            if not (0 <= cls_id < num_classes):
                invalid_lines += 1
                errors.append(f"[{split_name}] {label_file.name}:{line_no} class_id {cls_id} out of range [0, {num_classes - 1}]")
            if any(v < 0.0 or v > 1.0 for v in coords):
                invalid_lines += 1
                errors.append(f"[{split_name}] {label_file.name}:{line_no} bbox coordinate outside [0, 1]")

            key = str(cls_id)
            class_counts[key] = class_counts.get(key, 0) + 1

    print(
        f"  Split '{split_name}': {len(images)} images | "
        f"{missing_labels} missing label files | {invalid_lines} invalid lines"
    )
    return class_counts, hashes, errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate a YOLO dataset and detect split leakage.")
    parser.add_argument("--data", type=Path, required=True, help="Path to YOLO data.yaml")
    args = parser.parse_args()

    if not args.data.is_file():
        print(f"Error: data.yaml not found at {args.data}", file=sys.stderr)
        sys.exit(1)

    data = yaml.safe_load(args.data.read_text(encoding="utf-8")) or {}
    names = data.get("names", [])
    if isinstance(names, dict):
        num_classes = len(names)
    elif isinstance(names, list):
        num_classes = len(names)
    else:
        print("Error: data.yaml must define 'names' as a list or dict.", file=sys.stderr)
        sys.exit(1)

    if num_classes == 0:
        print("Error: No classes defined in data.yaml.", file=sys.stderr)
        sys.exit(1)

    print(f"Validating YOLO dataset: {args.data} ({num_classes} classes: {names})")
    all_errors: List[str] = []
    split_hashes: Dict[str, Set[str]] = {}

    for key in ("train", "val", "valid", "test"):
        if key not in data:
            continue
        split_dir = _resolve_split_dir(args.data, data[key])
        if split_dir is None:
            continue
        _counts, hashes, errs = _validate_split(key, split_dir, num_classes)
        split_hashes[key] = hashes
        all_errors.extend(errs)

    # Leakage check: pairwise overlap of SHA-256 image hashes across splits
    keys = list(split_hashes.keys())
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = keys[i], keys[j]
            overlap = split_hashes[a] & split_hashes[b]
            if overlap:
                all_errors.append(
                    f"DATA LEAKAGE: {len(overlap)} duplicate image(s) appear in both '{a}' and '{b}'!"
                )

    if all_errors:
        print("\nValidation FAILED:")
        for err in all_errors[:25]:
            print(f"  - {err}")
        if len(all_errors) > 25:
            print(f"  ... and {len(all_errors) - 25} more error(s).")
        sys.exit(1)

    print("\nValidation PASSED: No malformed boxes or cross-split duplicate images detected.")


if __name__ == "__main__":
    main()
