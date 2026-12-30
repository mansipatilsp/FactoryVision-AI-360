"""MacBook webcam capture utility for collecting custom automotive component images.

Saves images into `datasets/component_recognition/custom_raw/<class_name>/`
ready to upload and annotate in Roboflow (YOLO bounding-box format).

Note: Requires GUI OpenCV (`pip install opencv-python`, not headless) on macOS.
Controls:
  SPACE : Save current frame
  c     : Cycle active component class
  q     : Quit
"""

import argparse
from datetime import datetime
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "datasets" / "component_recognition" / "custom_raw"
DEFAULT_CLASSES = ["nut", "bolt", "screw", "gear", "engine_part", "washer"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Capture custom automotive component images.")
    parser.add_argument("--camera-index", type=int, default=0, help="OpenCV camera index (default: 0)")
    parser.add_argument(
        "--classes",
        nargs="+",
        default=DEFAULT_CLASSES,
        help="Component classes to cycle through during capture",
    )
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    return parser.parse_args()


def main() -> None:
    try:
        import cv2
    except ImportError:
        print("Error: opencv-python is not installed. Run: pip install opencv-python", file=sys.stderr)
        sys.exit(1)

    args = parse_args()
    classes = [c.strip().lower().replace(" ", "_") for c in args.classes if c.strip()]
    active_idx = 0
    saved_counts = {name: 0 for name in classes}

    for name in classes:
        (args.output_dir / name).mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(args.camera_index)
    if not cap.isOpened():
        print(
            f"Error: Could not open camera index {args.camera_index}. "
            "On macOS, grant Camera permission to Terminal/VS Code in System Settings -> Privacy & Security.",
            file=sys.stderr,
        )
        sys.exit(1)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)

    print("Webcam capture started. Controls: [SPACE]=capture, [c]=next class, [q]=quit")
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Warning: Failed to read frame from webcam.")
                break

            active_class = classes[active_idx]
            overlay = frame.copy()
            cv2.rectangle(overlay, (12, 12), (480, 78), (15, 23, 42), -1)
            cv2.putText(
                overlay,
                f"Class: {active_class}  |  Saved: {saved_counts[active_class]}",
                (24, 42),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (34, 211, 238),
                2,
            )
            cv2.putText(
                overlay,
                "[SPACE] Capture  [c] Next class  [q] Quit",
                (24, 68),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (226, 232, 240),
                1,
            )
            cv2.imshow("FactoryVision AI 360 - Dataset Capture", overlay)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            elif key == ord("c"):
                active_idx = (active_idx + 1) % len(classes)
                print(f"Switched active class to: {classes[active_idx]}")
            elif key == ord(" "):
                ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
                out_path = args.output_dir / active_class / f"{active_class}_{ts}.jpg"
                cv2.imwrite(str(out_path), frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
                saved_counts[active_class] += 1
                print(f"Saved: {out_path}")
    finally:
        cap.release()
        cv2.destroyAllWindows()

    print("\nSession summary:")
    for name, count in saved_counts.items():
        print(f"  - {name}: {count} image(s)")


if __name__ == "__main__":
    main()
