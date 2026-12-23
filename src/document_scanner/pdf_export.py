"""Export one or more processed images to a proportion-preserving PDF."""

from pathlib import Path
import re
from typing import List, Sequence, Tuple

import cv2
import numpy as np

from .image_io import load_image


A4_INCHES = (8.2677165354, 11.6929133858)
PAGE_PATTERN = re.compile(rb"/Type\s*/Page(?!s)\b")
MEDIA_BOX_PATTERN = re.compile(
    rb"/MediaBox\s*\[\s*0(?:\.0+)?\s+0(?:\.0+)?\s+([0-9.]+)\s+([0-9.]+)\s*\]"
)


def _load_pillow():
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - exercised only without optional dependency
        raise RuntimeError(
            "PDF export requires Pillow; install with: python -m pip install -e \".[pdf]\""
        ) from exc
    return Image


def _as_rgb(image: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        return cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
    if image.shape[2] == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    return cv2.cvtColor(image, cv2.COLOR_BGRA2RGB)


def _page_dimensions(
    image_width: int,
    image_height: int,
    orientation: str,
    dpi: int,
) -> Tuple[int, int]:
    if orientation not in {"auto", "portrait", "landscape"}:
        raise ValueError("orientation must be auto, portrait, or landscape")
    landscape = orientation == "landscape" or (
        orientation == "auto" and image_width > image_height
    )
    width_inches, height_inches = A4_INCHES
    if landscape:
        width_inches, height_inches = height_inches, width_inches
    return int(round(width_inches * dpi)), int(round(height_inches * dpi))


def inspect_generated_pdf(path: Path) -> List[Tuple[float, float]]:
    """Reopen a generated PDF and return page sizes from its page dictionaries."""

    path = Path(path)
    try:
        payload = path.read_bytes()
    except OSError as exc:
        raise OSError("unable to reopen generated PDF {}: {}".format(path, exc)) from exc
    if not payload.startswith(b"%PDF-") or b"%%EOF" not in payload[-1024:]:
        raise OSError("generated file does not have a complete PDF header and trailer")
    page_count = len(PAGE_PATTERN.findall(payload))
    media_boxes = [
        (float(match.group(1)), float(match.group(2)))
        for match in MEDIA_BOX_PATTERN.finditer(payload)
    ]
    if page_count <= 0 or len(media_boxes) != page_count:
        raise OSError("generated PDF page dictionaries could not be validated")
    return media_boxes


def export_images_to_pdf(
    image_paths: Sequence[Path],
    output_path: Path,
    orientation: str = "auto",
    margin_mm: float = 10.0,
    dpi: int = 150,
) -> Path:
    """Place each image on an A4 page without cropping or aspect distortion."""

    if not image_paths:
        raise ValueError("at least one image is required for PDF export")
    output_path = Path(output_path)
    if output_path.suffix.lower() != ".pdf":
        raise ValueError("PDF output path must end with .pdf")
    if not isinstance(dpi, int) or isinstance(dpi, bool) or dpi <= 0:
        raise ValueError("dpi must be a positive integer")
    if not np.isfinite(margin_mm) or margin_mm < 0:
        raise ValueError("margin_mm must be a finite non-negative number")

    Image = _load_pillow()
    resampling = getattr(Image, "Resampling", Image).LANCZOS
    pages: List[object] = []
    margin_px = int(round(float(margin_mm) / 25.4 * dpi))
    for image_path in image_paths:
        rgb = _as_rgb(load_image(Path(image_path)))
        image = Image.fromarray(rgb, mode="RGB")
        page_width, page_height = _page_dimensions(
            image.width, image.height, orientation, dpi
        )
        available_width = page_width - 2 * margin_px
        available_height = page_height - 2 * margin_px
        if available_width <= 0 or available_height <= 0:
            raise ValueError("margin leaves no printable area on the page")
        scale = min(available_width / image.width, available_height / image.height)
        fitted_size = (
            max(1, int(round(image.width * scale))),
            max(1, int(round(image.height * scale))),
        )
        fitted = image.resize(fitted_size, resampling)
        page = Image.new("RGB", (page_width, page_height), "white")
        offset = ((page_width - fitted.width) // 2, (page_height - fitted.height) // 2)
        page.paste(fitted, offset)
        pages.append(page)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    first, remaining = pages[0], pages[1:]
    first.save(
        str(output_path),
        "PDF",
        save_all=True,
        append_images=remaining,
        resolution=float(dpi),
    )
    if len(inspect_generated_pdf(output_path)) != len(pages):
        raise OSError("generated PDF page count does not match the input image count")
    return output_path
