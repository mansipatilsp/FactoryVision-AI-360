"""Inspect a defect detection dataset (MVTec AD style) and check for train/test leakage.

Counts normal (`good`) vs. defective images, reports resolution ranges, and checks
SHA-256 hashes across `train/` and `test/` to ensure zero duplicate leakage.
"""

import argparse
import hashlib
from pathlib import Path
import sys
from typing import Dict, Set

from PIL import Image

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _scan_dir(folder: Path) -> tuple[int, Set[str], Dict[str, int]]:
    count = 0
    hashes: Set[str] = set()
    sizes: Dict[str, int] = {}
    if not folder.is_dir():
        return count, hashes, sizes

    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in IMAGE_EXTS:
            continue
        count += 1
        hashes.add(_sha256(path))
        try:
            with Image.open(path) as img:
                key = f"{img.width}x{img.height}"
                sizes[key] = sizes.get(key, 0) + 1
        except Exception:
            pass
    return count, hashes, sizes


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate defect dataset counts and leakage.")
    parser.add_argument("--root", type=Path, required=True, help="Category root containing train/ and test/")
    args = parser.parse_args()

    if not args.root.is_dir():
        print(f"Error: Directory not found: {args.root}", file=sys.stderr)
        sys.exit(1)

    train_good = args.root / "train" / "good"
    test_dir = args.root / "test"

    tr_count, tr_hashes, tr_sizes = _scan_dir(train_good)
    print(f"Dataset root: {args.root}")
    print(f"  train/good : {tr_count} image(s) | resolutions: {dict(list(tr_sizes.items())[:5])}")

    if not test_dir.is_dir():
        print(f"  Warning    : test/ directory not found under {args.root}")
        return

    te_hashes: Set[str] = set()
    print("  test/ splits:")
    for sub in sorted(p for p in test_dir.iterdir() if p.is_dir()):
        sub_count, sub_hashes, _ = _scan_dir(sub)
        te_hashes |= sub_hashes
        kind = "NORMAL" if sub.name.lower() == "good" else "DEFECT"
        print(f"    - test/{sub.name:<18} [{kind:<6}] : {sub_count} image(s)")

    overlap = tr_hashes & te_hashes
    if overlap:
        print(f"\nDATA LEAKAGE DETECTED: {len(overlap)} duplicate image(s) exist in both train/good and test/!")
        sys.exit(1)

    print("\nDataset check PASSED: Zero exact duplicates between train/good and test/.")


if __name__ == "__main__":
    main()
