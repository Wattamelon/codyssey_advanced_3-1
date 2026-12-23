"""Reusable grayscale, Gaussian blur, and Canny edge operations."""

from dataclasses import dataclass
from pathlib import Path
from typing import Dict

import cv2
import numpy as np

from .config import ScannerConfig
from .image_io import load_image, save_image, validate_image


@dataclass(frozen=True)
class PreprocessingResult:
    """Immutable references to each preprocessing stage image."""

    original: np.ndarray
    grayscale: np.ndarray
    blurred: np.ndarray
    edges: np.ndarray


def to_grayscale(image: np.ndarray) -> np.ndarray:
    """Convert grayscale/BGR/BGRA uint8 input to an independent gray image."""

    validate_image(image)
    if image.ndim == 2:
        return image.copy()
    if image.shape[2] == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return cv2.cvtColor(image, cv2.COLOR_BGRA2GRAY)


def gaussian_blur(gray: np.ndarray, kernel_size: int) -> np.ndarray:
    """Suppress high-frequency noise with a square Gaussian kernel."""

    validate_image(gray)
    if gray.ndim != 2:
        raise ValueError("gaussian_blur expects a two-dimensional grayscale image")
    if not isinstance(kernel_size, int) or isinstance(kernel_size, bool):
        raise ValueError("blur kernel must be an integer")
    if kernel_size <= 0 or kernel_size % 2 == 0:
        raise ValueError("blur kernel must be a positive odd integer")
    return cv2.GaussianBlur(gray, (kernel_size, kernel_size), sigmaX=0)


def canny_edges(blurred: np.ndarray, low: int, high: int) -> np.ndarray:
    """Detect edges with validated Canny hysteresis thresholds."""

    validate_image(blurred)
    if blurred.ndim != 2:
        raise ValueError("canny_edges expects a two-dimensional grayscale image")
    if any(not isinstance(value, int) or isinstance(value, bool) for value in (low, high)):
        raise ValueError("Canny thresholds must be integers")
    if not 0 <= low < high <= 255:
        raise ValueError("Canny thresholds must satisfy 0 <= low < high <= 255")
    return cv2.Canny(blurred, threshold1=low, threshold2=high)


def preprocess_image(image: np.ndarray, config: ScannerConfig) -> PreprocessingResult:
    """Run all preprocessing stages without mutating the caller's image."""

    validate_image(image)
    config.validate()
    original = image.copy()
    grayscale = to_grayscale(original)
    blurred = gaussian_blur(grayscale, config.blur_kernel)
    edges = canny_edges(blurred, config.canny_low, config.canny_high)
    return PreprocessingResult(
        original=original,
        grayscale=grayscale,
        blurred=blurred,
        edges=edges,
    )


def preprocess_path(path: Path, config: ScannerConfig) -> PreprocessingResult:
    """Load an image path and run the preprocessing pipeline."""

    return preprocess_image(load_image(path), config)


def save_debug_stages(result: PreprocessingResult, output_dir: Path) -> Dict[str, Path]:
    """Save all stages for GUI-free inspection and return their paths."""

    output_dir = Path(output_dir)
    paths = {
        "original": output_dir / "01_original.png",
        "grayscale": output_dir / "02_grayscale.png",
        "blurred": output_dir / "03_blurred.png",
        "edges": output_dir / "04_edges.png",
    }
    save_image(paths["original"], result.original)
    save_image(paths["grayscale"], result.grayscale)
    save_image(paths["blurred"], result.blurred)
    save_image(paths["edges"], result.edges)
    return paths

