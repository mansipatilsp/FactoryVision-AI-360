"""Preflight environment checker for FactoryVision AI 360.

Run this before downloading large datasets (MVTec AD, MVTec AD 2, KolektorSDD)
or installing ML/CV training libraries on RAM-constrained machines (e.g., 8 GB M4).
"""

import os
from pathlib import Path
import platform
import shutil
import sys

try:
    import psutil
except ImportError:
    psutil = None

PROJECT_ROOT = Path(__file__).resolve().parents[2]
EXPECTED_DATASETS = [
    "component_recognition",
    "assembly_verification",
    "defect_detection",
    "predictive_quality",
    "predictive_maintenance",
    "synthetic_sensor_data",
]


def main() -> None:
    print("=" * 60)
    print("FactoryVision AI 360 — Environment & Resource Check")
    print("=" * 60)
    print(f"OS             : {platform.system()} {platform.release()}")
    print(f"Architecture   : {platform.machine()}")
    print(f"Python         : {sys.version.split()[0]}")
    print(f"Logical CPUs   : {os.cpu_count()}")
    print(f"Project Root   : {PROJECT_ROOT}")

    disk = shutil.disk_usage(PROJECT_ROOT)
    gb = 1024**3
    free_gb = disk.free / gb
    total_gb = disk.total / gb
    print(f"Disk Free/Total: {free_gb:.2f} GB / {total_gb:.2f} GB")

    if psutil is not None:
        vm = psutil.virtual_memory()
        ram_total = vm.total / gb
        ram_avail = vm.available / gb
        print(f"RAM Avail/Total: {ram_avail:.2f} GB / {ram_total:.2f} GB ({vm.percent:.1f}% used)")
        if ram_total <= 9.0:
            print(
                "Note           : <= 8-9 GB RAM detected. Keep LOW_RAM_MODE=true, "
                "use lightweight YOLO (n/s) at <= 640px, and avoid loading multiple models at once."
            )
    else:
        print("RAM            : psutil not installed (run `pip install -r requirements.txt`).")

    if free_gb < 15.0:
        print(
            "Warning        : Less than 15 GB free disk space. "
            "Check dataset sizes carefully before downloading MVTec AD / AD 2."
        )

    if platform.system() == "Darwin" and platform.machine() == "arm64":
        print("Accelerator    : Apple Silicon detected (MPS will be checked once PyTorch is installed in Phase 2).")
    else:
        print("Accelerator    : Non-Apple-Silicon host (CPU default; CUDA/GPU checked in Phase 2 if installed).")

    print("\nDataset directories:")
    for name in EXPECTED_DATASETS:
        path = PROJECT_ROOT / "datasets" / name
        status = "OK" if path.is_dir() else "MISSING"
        print(f"  - datasets/{name:<24} [{status}]")

    print("=" * 60)


if __name__ == "__main__":
    main()
