"""Unicode-safe image loading, validation, and saving helpers."""

from pathlib import Path

import cv2
import numpy as np


SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def validate_image(image: np.ndarray) -> None:
    """Validate the uint8 image formats supported by the scanner."""

    if not isinstance(image, np.ndarray) or image.size == 0:
        raise ValueError("image must be a non-empty NumPy array")
    if image.dtype != np.uint8:
        raise ValueError("image dtype must be uint8, found {}".format(image.dtype))
    if image.ndim == 2:
        return
    if image.ndim == 3 and image.shape[2] in (3, 4):
        return
    raise ValueError(
        "image must be grayscale, BGR, or BGRA; found shape {}".format(image.shape)
    )


def load_image(path: Path) -> np.ndarray:
    """Decode an image from a path, including Windows paths with Korean text."""

    path = Path(path)
    if path.suffix.lower() not in SUPPORTED_IMAGE_EXTENSIONS:
        raise ValueError("unsupported image extension: {}".format(path.suffix or "<none>"))
    if not path.is_file():
        raise ValueError("image file does not exist: {}".format(path))
    try:
        encoded = np.fromfile(str(path), dtype=np.uint8)
    except OSError as exc:
        raise ValueError("unable to read image {}: {}".format(path, exc)) from exc
    if encoded.size == 0:
        raise ValueError("image file is empty: {}".format(path))
    image = cv2.imdecode(encoded, cv2.IMREAD_UNCHANGED)
    if image is None or image.size == 0:
        raise ValueError("OpenCV could not decode image: {}".format(path))
    validate_image(image)
    return image


def save_image(path: Path, image: np.ndarray) -> Path:
    """Encode and save an image without relying on ASCII-only path handling."""

    path = Path(path)
    extension = path.suffix.lower()
    if extension not in SUPPORTED_IMAGE_EXTENSIONS:
        raise ValueError("unsupported output extension: {}".format(extension or "<none>"))
    validate_image(image)
    path.parent.mkdir(parents=True, exist_ok=True)
    success, encoded = cv2.imencode(extension, image)
    if not success:
        raise ValueError("OpenCV could not encode image as {}".format(extension))
    try:
        encoded.tofile(str(path))
    except OSError as exc:
        raise ValueError("unable to save image {}: {}".format(path, exc)) from exc
    return path

