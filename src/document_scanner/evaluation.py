"""Batch evaluation, human-label integration, and parameter experiments."""

from collections import Counter
import csv
from dataclasses import asdict, replace
import json
from pathlib import Path
from time import perf_counter
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import cv2
import numpy as np

from .config import ScannerConfig
from .dataset import EXPECTED_GROUP_COUNTS, load_metadata, validate_metadata
from .image_io import save_image, validate_image
from .models import ScanResult
from .pipeline import save_scan_result, scan_path


HUMAN_LABELS = {"success", "partial", "failure", "unreviewed"}


def load_human_labels(path: Optional[Path], expected_ids: Sequence[str]) -> Dict[str, Dict[str, Any]]:
    """Load labels and require exactly one record for every expected image."""

    if path is None or not path.is_file():
        return {
            image_id: {"label": "unreviewed", "failure_reasons": [], "notes": ""}
            for image_id in expected_ids
        }
    with path.open("r", encoding="utf-8") as stream:
        payload = json.load(stream)
    records = payload.get("records") if isinstance(payload, dict) else None
    if not isinstance(records, list):
        raise ValueError("evaluation labels must contain a records array")
    labels: Dict[str, Dict[str, Any]] = {}
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("each evaluation label must be an object")
        image_id = record.get("id")
        label = record.get("label")
        reasons = record.get("failure_reasons", [])
        notes = record.get("notes", "")
        if image_id in labels:
            raise ValueError("duplicate evaluation label id: {}".format(image_id))
        if label not in HUMAN_LABELS - {"unreviewed"}:
            raise ValueError("{} has invalid human label: {}".format(image_id, label))
        if not isinstance(reasons, list) or any(not isinstance(item, str) for item in reasons):
            raise ValueError("{} failure_reasons must be an array of strings".format(image_id))
        if not isinstance(notes, str):
            raise ValueError("{} notes must be a string".format(image_id))
        labels[str(image_id)] = {
            "label": label,
            "failure_reasons": reasons,
            "notes": notes,
        }
    missing = set(expected_ids) - set(labels)
    extra = set(labels) - set(expected_ids)
    if missing or extra:
        raise ValueError(
            "evaluation label ids mismatch; missing={}, extra={}".format(sorted(missing), sorted(extra))
        )
    return labels


def _to_bgr(image: np.ndarray) -> np.ndarray:
    validate_image(image)
    if image.ndim == 2:
        return cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    if image.shape[2] == 4:
        return cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)
    return image.copy()


def _panel(image: Optional[np.ndarray], title: str, width: int = 360, height: int = 300) -> np.ndarray:
    canvas = np.full((height, width, 3), 30, dtype=np.uint8)
    cv2.putText(canvas, title, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (240, 240, 240), 1, cv2.LINE_AA)
    if image is None:
        cv2.putText(canvas, "not available", (90, height // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 180, 255), 2, cv2.LINE_AA)
        return canvas
    source = _to_bgr(image)
    available_height = height - 36
    scale = min(width / source.shape[1], available_height / source.shape[0])
    resized = cv2.resize(
        source,
        (max(1, int(round(source.shape[1] * scale))), max(1, int(round(source.shape[0] * scale)))),
        interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR,
    )
    y = 34 + (available_height - resized.shape[0]) // 2
    x = (width - resized.shape[1]) // 2
    canvas[y:y + resized.shape[0], x:x + resized.shape[1]] = resized
    return canvas


def make_review_sheet(result: ScanResult, image_id: str) -> np.ndarray:
    """Create a four-panel image for human success/failure review."""

    last_stage = result.stages.final if result.stages.final is not None else result.stages.warped
    panels = [
        _panel(result.stages.original, "Original"),
        _panel(result.stages.edges, "Edges"),
        _panel(result.stages.contour_overlay, "Detected contour"),
        _panel(last_stage, "Final / warped"),
    ]
    sheet = np.hstack(panels)
    header = np.full((58, sheet.shape[1], 3), 20, dtype=np.uint8)
    text = "{} | auto={} | {}".format(image_id, result.status.value, result.message)
    cv2.putText(header, text[:150], (12, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (240, 240, 240), 1, cv2.LINE_AA)
    return np.vstack([header, sheet])


def _relative(path: Path, base: Path) -> str:
    return str(path.relative_to(base)).replace("\\", "/")


def summarize_labels(records: Sequence[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    """Summarize strict success rates; partial counts as official failure."""

    dimensions: List[Tuple[str, Optional[str]]] = [("overall", None)]
    dimensions.extend(("evaluation_group", name) for name in EXPECTED_GROUP_COUNTS)
    summaries: List[Dict[str, Any]] = []
    for dimension, group in dimensions:
        members = list(records) if group is None else [r for r in records if r["evaluation_group"] == group]
        counts = Counter(str(record["human_label"]) for record in members)
        reviewed = len(members) - counts["unreviewed"]
        official_successes = counts["success"]
        official_failures = counts["partial"] + counts["failure"]
        rate = (100.0 * official_successes / reviewed) if reviewed else None
        summaries.append(
            {
                "dimension": dimension,
                "group": group or "all",
                "test_count": len(members),
                "reviewed_count": reviewed,
                "success": counts["success"],
                "partial": counts["partial"],
                "failure": counts["failure"],
                "unreviewed": counts["unreviewed"],
                "official_failure": official_failures,
                "success_rate_percent": round(rate, 2) if rate is not None else None,
            }
        )
    return summaries


def _write_csv(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    if not rows:
        raise ValueError("cannot write empty evaluation CSV")
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def run_batch_evaluation(
    metadata_path: Path,
    labels_path: Optional[Path],
    project_root: Path,
    output_dir: Path,
    config: ScannerConfig,
) -> Dict[str, Any]:
    """Run all 20 images with one config and merge independent human labels."""

    validation = validate_metadata(metadata_path, project_root)
    if not validation.is_valid:
        raise ValueError(validation.format_text())
    config.validate()
    metadata = load_metadata(metadata_path)
    source_records = metadata["records"]
    ids = [str(record["id"]) for record in source_records]
    labels = load_human_labels(labels_path, ids)
    output_dir.mkdir(parents=True, exist_ok=True)
    items_dir = output_dir / "items"
    review_dir = output_dir / "review_sheets"
    review_dir.mkdir(parents=True, exist_ok=True)
    rows: List[Dict[str, Any]] = []

    for record in source_records:
        image_id = str(record["id"])
        started = perf_counter()
        result = scan_path(project_root / record["path"], config)
        elapsed_ms = (perf_counter() - started) * 1000.0
        item_dir = items_dir / image_id
        stage_paths = save_scan_result(result, item_dir)
        review_path = save_image(review_dir / "{}_review.png".format(image_id), make_review_sheet(result, image_id))
        label = labels[image_id]
        rows.append(
            {
                "id": image_id,
                "source_path": record["path"],
                "difficulty": record["difficulty"],
                "evaluation_group": record["evaluation_group"],
                "tags": "|".join(record["tags"]),
                "automatic_status": result.status.value,
                "human_label": label["label"],
                "failure_reasons": "|".join(label["failure_reasons"]),
                "reviewer_notes": label["notes"],
                "elapsed_ms": round(elapsed_ms, 3),
                "blur_kernel": config.blur_kernel,
                "canny_low": config.canny_low,
                "canny_high": config.canny_high,
                "min_area_ratio": config.min_contour_area_ratio,
                "epsilon_ratio": config.polygon_epsilon_ratio,
                "adaptive_block_size": config.adaptive_block_size,
                "adaptive_c": config.adaptive_c,
                "corners": json.dumps(result.corners.tolist()) if result.corners is not None else "",
                "result_json": _relative(stage_paths["result"], output_dir),
                "review_sheet": _relative(review_path, output_dir),
            }
        )

    summaries = summarize_labels(rows)
    _write_csv(output_dir / "evaluation_results.csv", rows)
    _write_csv(output_dir / "condition_summary.csv", summaries)
    payload = {
        "metadata": _relative(metadata_path, project_root),
        "labels": _relative(labels_path, project_root) if labels_path and labels_path.is_file() else None,
        "partial_policy": "partial is reported separately and counts as failure in the strict official success rate",
        "parameters": asdict(config),
        "records": rows,
        "summaries": summaries,
    }
    with (output_dir / "evaluation_results.json").open("w", encoding="utf-8") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
    return payload


def make_parameter_comparison(
    default_result: ScanResult,
    tuned_result: ScanResult,
    image_id: str,
    default_config: ScannerConfig,
    tuned_config: ScannerConfig,
) -> np.ndarray:
    """Create a side-by-side default/tuned overlay and final comparison."""

    default_row = np.hstack(
        [_panel(default_result.stages.contour_overlay, "Default contour", 480, 360), _panel(default_result.stages.final, "Default final", 480, 360)]
    )
    tuned_row = np.hstack(
        [_panel(tuned_result.stages.contour_overlay, "Tuned contour", 480, 360), _panel(tuned_result.stages.final, "Tuned final", 480, 360)]
    )
    header = np.full((78, 960, 3), 20, dtype=np.uint8)
    lines = [
        "{} default: blur={} Canny=({}, {}) eps={:.3f} area={:.2f}".format(
            image_id, default_config.blur_kernel, default_config.canny_low, default_config.canny_high,
            default_config.polygon_epsilon_ratio, default_config.min_contour_area_ratio,
        ),
        "tuned: blur={} Canny=({}, {}) eps={:.3f} area={:.2f}".format(
            tuned_config.blur_kernel, tuned_config.canny_low, tuned_config.canny_high,
            tuned_config.polygon_epsilon_ratio, tuned_config.min_contour_area_ratio,
        ),
    ]
    for index, line in enumerate(lines):
        cv2.putText(header, line, (10, 28 + index * 32), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (240, 240, 240), 1, cv2.LINE_AA)
    return np.vstack([header, default_row, tuned_row])


def run_parameter_experiments(
    metadata_path: Path,
    experiment_path: Path,
    project_root: Path,
    output_dir: Path,
) -> Dict[str, Any]:
    """Run declared default/tuned cases and a cross-image transfer matrix."""

    metadata = load_metadata(metadata_path)
    by_id = {str(record["id"]): record for record in metadata["records"]}
    with experiment_path.open("r", encoding="utf-8") as stream:
        specification = json.load(stream)
    default_config = ScannerConfig(**specification["default_parameters"])
    default_config.validate()
    output_dir.mkdir(parents=True, exist_ok=True)
    results: List[Dict[str, Any]] = []
    tuned_configs: Dict[str, ScannerConfig] = {}

    for case in specification["cases"]:
        image_id = str(case["id"])
        if image_id not in by_id:
            raise ValueError("unknown experiment id: {}".format(image_id))
        tuned = replace(default_config, **case["tuned_parameters"])
        tuned.validate()
        tuned_configs[image_id] = tuned
        source_path = project_root / by_id[image_id]["path"]
        default_result = scan_path(source_path, default_config)
        tuned_result = scan_path(source_path, tuned)
        comparison_path = save_image(
            output_dir / "{}_default_vs_tuned.png".format(image_id),
            make_parameter_comparison(default_result, tuned_result, image_id, default_config, tuned),
        )
        results.append(
            {
                "id": image_id,
                "default_status": default_result.status.value,
                "tuned_status": tuned_result.status.value,
                "default_parameters": asdict(default_config),
                "tuned_parameters": asdict(tuned),
                "comparison_image": comparison_path.name,
                "human_observation": case.get("human_observation", "pending review"),
            }
        )

    transfer_rows: List[Dict[str, Any]] = []
    transfer_ids = [str(value) for value in specification["transfer_image_ids"]]
    parameter_sets: List[Tuple[str, ScannerConfig]] = [("default", default_config)]
    parameter_sets.extend(("tuned_for_{}".format(image_id), config) for image_id, config in tuned_configs.items())
    for parameter_name, config in parameter_sets:
        for image_id in transfer_ids:
            result = scan_path(project_root / by_id[image_id]["path"], config)
            transfer_rows.append(
                {
                    "parameter_set": parameter_name,
                    "image_id": image_id,
                    "automatic_status": result.status.value,
                    "message": result.message,
                    "blur_kernel": config.blur_kernel,
                    "canny_low": config.canny_low,
                    "canny_high": config.canny_high,
                    "epsilon_ratio": config.polygon_epsilon_ratio,
                    "min_area_ratio": config.min_contour_area_ratio,
                }
            )
    _write_csv(output_dir / "parameter_transfer.csv", transfer_rows)
    payload = {"cases": results, "transfer_results": transfer_rows}
    with (output_dir / "parameter_experiments.json").open("w", encoding="utf-8") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
    return payload


