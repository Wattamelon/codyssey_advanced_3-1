"""Adaptive thresholding and scan enhancement operations."""

import cv2
import numpy as np

from .image_io import validate_image
from .preprocessing import to_grayscale


def adaptive_threshold(image: np.ndarray, block_size: int, c_value: float) -> np.ndarray:
    """Create a binary scan using local Gaussian-weighted thresholds."""

    validate_image(image)
    if not isinstance(block_size, int) or isinstance(block_size, bool):
        raise ValueError("adaptive block size must be an integer")
    if block_size < 3 or block_size % 2 == 0:
        raise ValueError("adaptive block size must be an odd integer >= 3")
    if not isinstance(c_value, (int, float)) or isinstance(c_value, bool):
        raise ValueError("adaptive C must be numeric")
    gray = to_grayscale(image)
    if block_size > min(gray.shape):
        raise ValueError(
            "adaptive block size {} exceeds the smaller image dimension {}".format(
                block_size, min(gray.shape)
            )
        )
    return cv2.adaptiveThreshold(
        gray,
        maxValue=255,
        adaptiveMethod=cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        thresholdType=cv2.THRESH_BINARY,
        blockSize=block_size,
        C=float(c_value),
    )

