"""Download public UCI ML datasets (AI4I 2020 & SECOM) into datasets/*/raw/.

Checks available disk space before downloading and reports clear errors if
network access is unavailable (never silently substitutes unrelated data).
"""

import argparse
from pathlib import Path
import shutil
import sys
import urllib.request
import zipfile

PROJECT_ROOT = Path(__file__).resolve().parents[2]

AI4I_ZIP_URL = "https://archive.ics.uci.edu/static/public/601/ai4i+2020+predictive+maintenance+dataset.zip"
SECOM_ZIP_URL = "https://archive.ics.uci.edu/static/public/179/secom.zip"


def _download_and_extract(url: str, target_dir: Path, label: str) -> None:
    free_gb = shutil.disk_usage(PROJECT_ROOT).free / (1024**3)
    if free_gb < 1.0:
        print(f"Error: Insufficient disk space ({free_gb:.2f} GB free).", file=sys.stderr)
        sys.exit(1)

    target_dir.mkdir(parents=True, exist_ok=True)
    zip_path = target_dir / f"{label}.zip"
    print(f"Downloading {label} from {url} ...")
    try:
        urllib.request.urlretrieve(url, zip_path)
    except Exception as exc:
        print(f"Download failed for {label}: {exc}", file=sys.stderr)
        sys.exit(1)

    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(target_dir)
    zip_path.unlink(missing_ok=True)
    print(f"Extracted {label} into {target_dir}")
    for entry in sorted(target_dir.iterdir()):
        print(f"  - {entry.name} ({entry.stat().st_size:,} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Download AI4I 2020 and/or SECOM datasets from UCI.")
    parser.add_argument("--dataset", choices=["ai4i", "secom", "all"], default="all")
    args = parser.parse_args()

    if args.dataset in ("ai4i", "all"):
        _download_and_extract(
            AI4I_ZIP_URL,
            PROJECT_ROOT / "datasets" / "predictive_maintenance" / "raw",
            "ai4i2020",
        )
    if args.dataset in ("secom", "all"):
        _download_and_extract(
            SECOM_ZIP_URL,
            PROJECT_ROOT / "datasets" / "predictive_quality" / "raw",
            "secom",
        )


if __name__ == "__main__":
    main()
