"""Educational NumPy Gaussian convolution implementations and benchmark helpers."""

import json
from pathlib import Path
from time import perf_counter
from typing import Any, Callable, Dict, List

import cv2
import numpy as np

from .image_io import validate_image
from .preprocessing import to_grayscale


def default_gaussian_sigma(kernel_size: int) -> float:
    """Return OpenCV's documented sigma heuristic for an odd kernel size."""

    _validate_kernel_size(kernel_size)
    return 0.3 * ((kernel_size - 1) * 0.5 - 1) + 0.8


def _validate_kernel_size(kernel_size: int) -> None:
    if not isinstance(kernel_size, int) or isinstance(kernel_size, bool):
        raise ValueError("kernel_size must be an integer")
    if kernel_size <= 0 or kernel_size % 2 == 0:
        raise ValueError("kernel_size must be a positive odd integer")


def gaussian_kernel(kernel_size: int, sigma: float = 0.0) -> np.ndarray:
    """Generate a normalized square Gaussian kernel using only NumPy."""

    _validate_kernel_size(kernel_size)
    if sigma == 0.0:
        sigma = default_gaussian_sigma(kernel_size)
    if not np.isfinite(sigma) or sigma <= 0.0:
        raise ValueError("sigma must be a positive finite number")
    radius = kernel_size // 2
    coordinates = np.arange(-radius, radius + 1, dtype=np.float64)
    one_dimensional = np.exp(-(coordinates ** 2) / (2.0 * float(sigma) ** 2))
    one_dimensional /= one_dimensional.sum()
    kernel = np.outer(one_dimensional, one_dimensional)
    kernel /= kernel.sum()
    return kernel


def _validate_gray(gray: np.ndarray) -> None:
    validate_image(gray)
    if gray.ndim != 2:
        raise ValueError("Gaussian convolution expects a two-dimensional grayscale image")


def _to_uint8(values: np.ndarray) -> np.ndarray:
    return np.clip(np.rint(values), 0, 255).astype(np.uint8)


def gaussian_blur_loop(gray: np.ndarray, kernel_size: int, sigma: float = 0.0) -> np.ndarray:
    """Blur with NumPy padding and explicit nested pixel loops.

    ``reflect`` matches OpenCV's default ``BORDER_REFLECT_101`` behavior. The
    implementation is intentionally educational rather than performance-oriented.
    """

    _validate_gray(gray)
    kernel = gaussian_kernel(kernel_size, sigma)
    radius = kernel_size // 2
    padded = np.pad(gray.astype(np.float64), radius, mode="reflect")
    output = np.empty(gray.shape, dtype=np.float64)
    for row in range(gray.shape[0]):
        for column in range(gray.shape[1]):
            window = padded[row : row + kernel_size, column : column + kernel_size]
            output[row, column] = float(np.sum(window * kernel))
    return _to_uint8(output)


def gaussian_blur_vectorized(
    gray: np.ndarray,
    kernel_size: int,
    sigma: float = 0.0,
) -> np.ndarray:
    """Blur with a sliding-window view and vectorized tensor contraction."""

    _validate_gray(gray)
    kernel = gaussian_kernel(kernel_size, sigma)
    radius = kernel_size // 2
    padded = np.pad(gray.astype(np.float64), radius, mode="reflect")
    windows = np.lib.stride_tricks.sliding_window_view(
        padded, (kernel_size, kernel_size)
    )
    output = np.einsum("ijkl,kl->ij", windows, kernel, optimize=True)
    return _to_uint8(output)


def _median_elapsed(operation: Callable[[], np.ndarray], repeats: int) -> float:
    elapsed: List[float] = []
    for _ in range(repeats):
        started = perf_counter()
        operation()
        elapsed.append((perf_counter() - started) * 1000.0)
    return float(np.median(np.asarray(elapsed, dtype=np.float64)))


def benchmark_gaussian_methods(
    image: np.ndarray,
    kernel_size: int = 5,
    repeats: int = 3,
    max_dimension: int = 256,
) -> Dict[str, Any]:
    """Benchmark loop, vectorized, and OpenCV blur on the same grayscale image."""

    if not isinstance(repeats, int) or isinstance(repeats, bool) or repeats <= 0:
        raise ValueError("repeats must be a positive integer")
    if not isinstance(max_dimension, int) or max_dimension <= 0:
        raise ValueError("max_dimension must be a positive integer")
    gray = to_grayscale(image)
    height, width = gray.shape
    scale = min(1.0, max_dimension / max(height, width))
    if scale < 1.0:
        gray = cv2.resize(
            gray,
            (max(1, int(round(width * scale))), max(1, int(round(height * scale)))),
            interpolation=cv2.INTER_AREA,
        )
    sigma = default_gaussian_sigma(kernel_size)
    loop_result = gaussian_blur_loop(gray, kernel_size, sigma)
    vector_result = gaussian_blur_vectorized(gray, kernel_size, sigma)
    opencv_result = cv2.GaussianBlur(
        gray,
        (kernel_size, kernel_size),
        sigmaX=sigma,
        borderType=cv2.BORDER_DEFAULT,
    )
    difference = np.abs(vector_result.astype(np.int16) - opencv_result.astype(np.int16))
    return {
        "input_shape": list(gray.shape),
        "kernel_size": kernel_size,
        "sigma": sigma,
        "padding": "reflect (OpenCV BORDER_REFLECT_101 equivalent)",
        "repeats": repeats,
        "median_ms": {
            "numpy_loop": _median_elapsed(
                lambda: gaussian_blur_loop(gray, kernel_size, sigma), repeats
            ),
            "numpy_vectorized": _median_elapsed(
                lambda: gaussian_blur_vectorized(gray, kernel_size, sigma), repeats
            ),
            "opencv": _median_elapsed(
                lambda: cv2.GaussianBlur(
                    gray,
                    (kernel_size, kernel_size),
                    sigmaX=sigma,
                    borderType=cv2.BORDER_DEFAULT,
                ),
                repeats,
            ),
        },
        "agreement": {
            "loop_equals_vectorized": bool(np.array_equal(loop_result, vector_result)),
            "opencv_mean_absolute_error": float(difference.mean()),
            "opencv_max_absolute_error": int(difference.max()),
        },
    }


def save_benchmark(payload: Dict[str, Any], output_path: Path) -> Path:
    """Write a reproducible benchmark payload as UTF-8 JSON."""

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
    return output_path
