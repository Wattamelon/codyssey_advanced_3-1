"""Orchestration for document detection, rectification, and enhancement."""

import json
from pathlib import Path
from typing import Dict

import cv2
import numpy as np

from .config import ScannerConfig
from .detection import draw_document_overlay, find_document_candidate
from .geometry import order_points, warp_document
from .image_io import load_image, save_image, validate_image
from .models import PipelineStages, ScanResult, ScanStatus
from .postprocessing import adaptive_threshold
from .preprocessing import preprocess_image


def scan_image(image: np.ndarray, config: ScannerConfig) -> ScanResult:
    """Run the complete rule-based scan pipeline on an in-memory image."""

    try:
        validate_image(image)
        config.validate()
        preprocessed = preprocess_image(image, config)
    except ValueError as exc:
        return ScanResult(
            status=ScanStatus.INVALID_INPUT,
            stages=PipelineStages(original=None),
            message=str(exc),
        )
    except cv2.error as exc:
        return ScanResult(
            status=ScanStatus.PROCESSING_ERROR,
            stages=PipelineStages(original=image.copy()),
            message="OpenCV preprocessing error: {}".format(exc),
        )

    stages = PipelineStages(
        original=preprocessed.original,
        grayscale=preprocessed.grayscale,
        blurred=preprocessed.blurred,
        edges=preprocessed.edges,
    )
    try:
        candidate = find_document_candidate(
            preprocessed.edges,
            min_area_ratio=config.min_contour_area_ratio,
            epsilon_ratio=config.polygon_epsilon_ratio,
        )
        if candidate is None:
            stages.contour_overlay = draw_document_overlay(preprocessed.original, None)
            return ScanResult(
                status=ScanStatus.DOCUMENT_NOT_FOUND,
                stages=stages,
                message="no convex four-corner contour passed the area threshold",
            )

        ordered = order_points(candidate.corners)
        stages.contour_overlay = draw_document_overlay(preprocessed.original, ordered)
        stages.warped, ordered = warp_document(preprocessed.original, ordered)
        stages.final = adaptive_threshold(
            stages.warped,
            block_size=config.adaptive_block_size,
            c_value=config.adaptive_c,
        )
        return ScanResult(
            status=ScanStatus.SUCCESS,
            stages=stages,
            corners=ordered,
            message="document detected (area ratio {:.3f})".format(candidate.area_ratio),
        )
    except (ValueError, RuntimeError, cv2.error) as exc:
        return ScanResult(
            status=ScanStatus.PROCESSING_ERROR,
            stages=stages,
            message=str(exc),
        )


def scan_path(path: Path, config: ScannerConfig) -> ScanResult:
    """Load a path and return a structured result instead of raising."""

    try:
        image = load_image(path)
    except ValueError as exc:
        return ScanResult(
            status=ScanStatus.INVALID_INPUT,
            stages=PipelineStages(original=None),
            message=str(exc),
        )
    return scan_image(image, config)


def save_scan_result(result: ScanResult, output_dir: Path) -> Dict[str, Path]:
    """Save every available stage plus a JSON status record."""

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    stage_values = (
        ("original", "01_original.png", result.stages.original),
        ("grayscale", "02_grayscale.png", result.stages.grayscale),
        ("blurred", "03_blurred.png", result.stages.blurred),
        ("edges", "04_edges.png", result.stages.edges),
        ("contour_overlay", "05_contour_overlay.png", result.stages.contour_overlay),
        ("warped", "06_warped.png", result.stages.warped),
        ("final", "07_final.png", result.stages.final),
    )
    paths: Dict[str, Path] = {}
    for stage_name, filename, image in stage_values:
        if image is not None:
            paths[stage_name] = save_image(output_dir / filename, image)
    status_path = output_dir / "result.json"
    payload = {
        "status": result.status.value,
        "message": result.message,
        "corners": result.corners.tolist() if result.corners is not None else None,
        "stages": {name: str(path.name) for name, path in paths.items()},
    }
    with status_path.open("w", encoding="utf-8") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
    paths["result"] = status_path
    return paths

