"""Unit tests for the live OpenCV + YOLO webcam helper functions."""

from pathlib import Path

import pytest

from scripts.live_cam_yolo import evaluate_live_counts, parse_args, resolve_weights


def test_parse_args_defaults() -> None:
    args = parse_args([])
    assert args.mode == "components"
    assert args.imgsz == 640
    assert args.camera_index == 0
    assert args.allow_coco_fallback is False


def test_evaluate_live_counts_pass_and_fail() -> None:
    verdict_ok, issues_ok = evaluate_live_counts({"bolt": 4, "nut": 4}, {"bolt": 4, "nut": 4})
    assert verdict_ok == "PASS"
    assert issues_ok == []

    verdict_fail, issues_fail = evaluate_live_counts(
        {"bolt": 2, "nut": 5, "screw": 1},
        {"bolt": 4, "nut": 4},
        allow_unexpected=False,
    )
    assert verdict_fail == "FAIL"
    assert any("MISSING bolt" in i for i in issues_fail)
    assert any("EXCESS nut" in i for i in issues_fail)
    assert any("UNEXPECTED screw" in i for i in issues_fail)


def test_resolve_weights_coco_fallback_flag() -> None:
    weights, is_custom = resolve_weights("components", None, allow_coco_fallback=True)
    if Path(weights).name == "yolo11n.pt":
        assert is_custom is False
    else:
        assert is_custom is True


def test_resolve_weights_missing_explicit_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        resolve_weights("defects", tmp_path / "nonexistent.pt", allow_coco_fallback=False)
