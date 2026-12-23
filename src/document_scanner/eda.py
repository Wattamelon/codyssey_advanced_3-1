"""Reproducible exploratory analysis for the document image dataset."""

from collections import defaultdict
import csv
import json
import os
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Sequence, Tuple

import cv2
import numpy as np

os.environ.setdefault(
    "MPLCONFIGDIR",
    str(Path(__file__).resolve().parents[2] / ".cache" / "matplotlib"),
)

import matplotlib  # noqa: E402

matplotlib.use("Agg")
from matplotlib import pyplot as plt  # noqa: E402

from .dataset import load_metadata, validate_metadata
from .image_io import load_image


DARK_THRESHOLD = 64
BRIGHT_THRESHOLD = 192
STAT_FIELDS = (
    "min_brightness",
    "max_brightness",
    "mean_brightness",
    "median_brightness",
    "std_brightness",
    "p01",
    "p05",
    "p25",
    "p75",
    "p95",
    "p99",
    "contrast_p95_p05",
    "dark_pixel_ratio",
    "bright_pixel_ratio",
)


def to_grayscale(image: np.ndarray) -> np.ndarray:
    """Convert uint8 OpenCV BGR/BGRA input to a 2-D grayscale array.

    OpenCV's conversion applies the standard weighted luminance transform
    approximately equivalent to ``0.114 B + 0.587 G + 0.299 R``.
    """

    if not isinstance(image, np.ndarray) or image.size == 0:
        raise ValueError("image must be a non-empty NumPy array")
    if image.dtype != np.uint8:
        raise ValueError("image dtype must be uint8, found {}".format(image.dtype))
    if image.ndim == 2:
        return image.copy()
    if image.ndim != 3:
        raise ValueError("image must have 2 or 3 dimensions")
    channels = image.shape[2]
    if channels == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    if channels == 4:
        return cv2.cvtColor(image, cv2.COLOR_BGRA2GRAY)
    raise ValueError("unsupported channel count: {}".format(channels))


def compute_statistics(gray: np.ndarray) -> Tuple[Dict[str, Any], np.ndarray]:
    """Return brightness statistics and an exact 256-bin histogram."""

    if not isinstance(gray, np.ndarray) or gray.size == 0:
        raise ValueError("grayscale image must be a non-empty NumPy array")
    if gray.ndim != 2:
        raise ValueError("grayscale image must be two-dimensional")
    if gray.dtype != np.uint8:
        raise ValueError("grayscale image dtype must be uint8")

    flat = gray.reshape(-1)
    histogram = np.bincount(flat, minlength=256).astype(np.int64)
    percentiles = np.percentile(flat, [1, 5, 25, 50, 75, 95, 99])
    stats: Dict[str, Any] = {
        "pixel_count": int(flat.size),
        "min_brightness": int(flat.min()),
        "max_brightness": int(flat.max()),
        "mean_brightness": float(flat.mean()),
        "median_brightness": float(percentiles[3]),
        "std_brightness": float(flat.std()),
        "p01": float(percentiles[0]),
        "p05": float(percentiles[1]),
        "p25": float(percentiles[2]),
        "p75": float(percentiles[4]),
        "p95": float(percentiles[5]),
        "p99": float(percentiles[6]),
        "contrast_p95_p05": float(percentiles[5] - percentiles[1]),
        "dark_pixel_ratio": float(np.count_nonzero(flat < DARK_THRESHOLD) / flat.size),
        "bright_pixel_ratio": float(np.count_nonzero(flat > BRIGHT_THRESHOLD) / flat.size),
    }
    return stats, histogram


def analyze_record(record: Mapping[str, Any], project_root: Path) -> Tuple[Dict[str, Any], np.ndarray]:
    """Analyze one metadata record and preserve its grouping fields."""

    image_path = project_root / Path(str(record["path"]))
    image = load_image(image_path)
    gray = to_grayscale(image)
    stats, histogram = compute_statistics(gray)
    channels = 1 if image.ndim == 2 else int(image.shape[2])
    row: Dict[str, Any] = {
        "id": record["id"],
        "path": record["path"],
        "difficulty": record["difficulty"],
        "evaluation_group": record["evaluation_group"],
        "width": int(image.shape[1]),
        "height": int(image.shape[0]),
        "channels": channels,
        "dtype": str(image.dtype),
    }
    row.update(stats)
    return row, histogram


def aggregate_statistics(rows: Sequence[Mapping[str, Any]], field_name: str) -> List[Dict[str, Any]]:
    """Average image-level statistics for each value of ``field_name``."""

    groups: Dict[str, List[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[str(row[field_name])].append(row)
    output: List[Dict[str, Any]] = []
    for group_name in sorted(groups):
        members = groups[group_name]
        result: Dict[str, Any] = {
            "dimension": field_name,
            "group": group_name,
            "image_count": len(members),
            "total_pixels": sum(int(item["pixel_count"]) for item in members),
        }
        for stat_name in STAT_FIELDS:
            result[stat_name + "_mean"] = float(
                np.mean([float(item[stat_name]) for item in members])
            )
        output.append(result)
    return output


def average_histograms(
    rows: Sequence[Mapping[str, Any]],
    histograms: Mapping[str, np.ndarray],
    field_name: str,
) -> Dict[str, np.ndarray]:
    """Average normalized histograms so image resolution does not bias groups."""

    grouped: Dict[str, List[np.ndarray]] = defaultdict(list)
    for row in rows:
        histogram = histograms[str(row["id"])].astype(np.float64)
        grouped[str(row[field_name])].append(histogram / histogram.sum())
    return {
        group_name: np.mean(np.stack(values), axis=0)
        for group_name, values in sorted(grouped.items())
    }


def _write_csv(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    if not rows:
        raise ValueError("cannot write an empty CSV")
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _plot_single_histogram(path: Path, image_id: str, histogram: np.ndarray) -> None:
    relative = histogram / histogram.sum()
    figure, axis = plt.subplots(figsize=(8, 4.5))
    axis.plot(np.arange(256), relative, color="#2457A6", linewidth=1.2)
    axis.axvline(DARK_THRESHOLD, color="#333333", linestyle="--", linewidth=0.8)
    axis.axvline(BRIGHT_THRESHOLD, color="#999999", linestyle="--", linewidth=0.8)
    axis.set(title="Brightness histogram: {}".format(image_id), xlabel="Brightness (0-255)", ylabel="Pixel ratio")
    axis.set_xlim(0, 255)
    axis.set_ylim(bottom=0)
    axis.grid(alpha=0.2)
    figure.tight_layout()
    figure.savefig(path, dpi=140)
    plt.close(figure)


def _plot_group_histograms(path: Path, grouped: Mapping[str, np.ndarray], title: str) -> None:
    figure, axis = plt.subplots(figsize=(9, 5))
    for group_name, histogram in grouped.items():
        axis.plot(np.arange(256), histogram, linewidth=1.5, label=group_name)
    axis.axvspan(0, DARK_THRESHOLD - 1, color="black", alpha=0.06, label="dark pixels (<64)")
    axis.set(title=title, xlabel="Brightness (0-255)", ylabel="Mean pixel ratio per image")
    axis.set_xlim(0, 255)
    axis.set_ylim(bottom=0)
    axis.grid(alpha=0.2)
    axis.legend()
    figure.tight_layout()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def _plot_brightness_boxplot(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    names = sorted({str(row["evaluation_group"]) for row in rows})
    values = [
        [float(row["mean_brightness"]) for row in rows if row["evaluation_group"] == name]
        for name in names
    ]
    figure, axis = plt.subplots(figsize=(9, 5))
    axis.boxplot(values, showmeans=True)
    axis.set_xticks(np.arange(1, len(names) + 1))
    axis.set_xticklabels(names)
    axis.set(title="Mean brightness by evaluation group", ylabel="Mean grayscale brightness (0-255)")
    axis.set_ylim(0, 255)
    axis.grid(axis="y", alpha=0.2)
    figure.tight_layout()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def run_eda(metadata_path: Path, project_root: Path, output_dir: Path) -> Dict[str, Any]:
    """Run the complete EDA and write deterministic tabular/visual outputs."""

    validation = validate_metadata(metadata_path, project_root)
    if not validation.is_valid:
        raise ValueError(validation.format_text())
    payload = load_metadata(metadata_path)
    records = payload["records"]
    if not records:
        raise ValueError("metadata contains no image records")

    histogram_dir = output_dir / "histograms"
    histogram_dir.mkdir(parents=True, exist_ok=True)
    rows: List[Dict[str, Any]] = []
    histograms: Dict[str, np.ndarray] = {}
    for record in records:
        row, histogram = analyze_record(record, project_root)
        rows.append(row)
        histograms[str(row["id"])] = histogram
        _plot_single_histogram(histogram_dir / "{}.png".format(row["id"]), str(row["id"]), histogram)

    group_rows = aggregate_statistics(rows, "difficulty")
    group_rows.extend(aggregate_statistics(rows, "evaluation_group"))
    _write_csv(output_dir / "image_statistics.csv", rows)
    _write_csv(output_dir / "group_statistics.csv", group_rows)

    histogram_payload = {
        image_id: [int(value) for value in histogram.tolist()]
        for image_id, histogram in histograms.items()
    }
    with (output_dir / "histograms.json").open("w", encoding="utf-8") as stream:
        json.dump(histogram_payload, stream, ensure_ascii=False, indent=2)

    difficulty_histograms = average_histograms(rows, histograms, "difficulty")
    evaluation_histograms = average_histograms(rows, histograms, "evaluation_group")
    _plot_group_histograms(
        output_dir / "difficulty_histograms.png",
        difficulty_histograms,
        "Easy vs hard brightness distributions",
    )
    _plot_group_histograms(
        output_dir / "evaluation_group_histograms.png",
        evaluation_histograms,
        "Brightness distributions by evaluation group",
    )
    _plot_brightness_boxplot(output_dir / "brightness_by_group.png", rows)

    summary = {
        "metadata": str(metadata_path.relative_to(project_root)).replace("\\", "/"),
        "image_count": len(rows),
        "dark_threshold": DARK_THRESHOLD,
        "bright_threshold": BRIGHT_THRESHOLD,
        "image_statistics": rows,
        "group_statistics": group_rows,
    }
    with (output_dir / "summary.json").open("w", encoding="utf-8") as stream:
        json.dump(summary, stream, ensure_ascii=False, indent=2)
    return summary

