"""Interactive OpenCV desktop UI for tuning and saving document scans."""

from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
import re
from typing import Optional, Tuple

import cv2
import numpy as np

from .config import ScannerConfig
from .image_io import load_image, save_image, validate_image
from .models import ScanResult, ScanStatus
from .pipeline import scan_image


WINDOW_ORIGINAL = "Document Scanner - Original"
WINDOW_PREPROCESSED = "Document Scanner - Preprocessed"
WINDOW_EDGES = "Document Scanner - Edges"
WINDOW_CONTOURS = "Document Scanner - Contours"
WINDOW_RESULT = "Document Scanner - Result"
WINDOW_CONTROLS = "Document Scanner - Controls"

TRACKBAR_BLUR = "Blur Kernel"
TRACKBAR_CANNY_LOW = "Canny Low"
TRACKBAR_CANNY_HIGH = "Canny High"


class GuiUnavailableError(RuntimeError):
    """Raised when the current OpenCV build cannot create desktop windows."""


@dataclass(frozen=True)
class InteractiveRunSummary:
    """Summary returned after the GUI closes, useful for testing and logging."""

    recalculation_count: int
    last_status: ScanStatus
    saved_path: Optional[Path]


def normalize_trackbar_values(blur: int, low: int, high: int) -> Tuple[int, int, int]:
    """Convert raw trackbar positions to a valid scanner parameter triple."""

    kernel = max(1, min(31, int(blur)))
    if kernel % 2 == 0:
        kernel = kernel + 1 if kernel < 31 else kernel - 1
    low_value = max(0, min(255, int(low)))
    high_value = max(0, min(255, int(high)))
    if low_value >= high_value:
        if low_value < 255:
            high_value = low_value + 1
        else:
            low_value, high_value = 254, 255
    return kernel, low_value, high_value


def config_from_trackbar(
    base_config: ScannerConfig,
    blur: int,
    low: int,
    high: int,
) -> ScannerConfig:
    """Preserve non-GUI parameters while applying validated trackbar values."""

    kernel, low_value, high_value = normalize_trackbar_values(blur, low, high)
    config = replace(
        base_config,
        blur_kernel=kernel,
        canny_low=low_value,
        canny_high=high_value,
    )
    config.validate()
    return config


def fit_for_display(
    image: np.ndarray,
    max_width: int = 960,
    max_height: int = 720,
) -> np.ndarray:
    """Return a display-only copy, downscaling with preserved aspect ratio."""

    validate_image(image)
    if max_width <= 0 or max_height <= 0:
        raise ValueError("display bounds must be positive")
    height, width = image.shape[:2]
    scale = min(1.0, max_width / width, max_height / height)
    if scale == 1.0:
        return image.copy()
    display_width = max(1, int(round(width * scale)))
    display_height = max(1, int(round(height * scale)))
    return cv2.resize(image, (display_width, display_height), interpolation=cv2.INTER_AREA)


def _status_panel(result: ScanResult, width: int = 720, height: int = 220) -> np.ndarray:
    panel = np.zeros((height, width, 3), dtype=np.uint8)
    is_error = result.status in (ScanStatus.INVALID_INPUT, ScanStatus.PROCESSING_ERROR)
    color = (40, 40, 230) if is_error else (0, 190, 255)
    cv2.putText(
        panel,
        "Status: {}".format(result.status.value),
        (24, 65),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.0,
        color,
        2,
        cv2.LINE_AA,
    )
    message = result.message if len(result.message) <= 80 else result.message[:77] + "..."
    cv2.putText(
        panel,
        message,
        (24, 115),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (230, 230, 230),
        1,
        cv2.LINE_AA,
    )
    cv2.putText(
        panel,
        "Adjust trackbars, press S to save, Q or ESC to quit",
        (24, 175),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (180, 180, 180),
        1,
        cv2.LINE_AA,
    )
    return panel


def _control_panel(config: ScannerConfig, result: ScanResult) -> np.ndarray:
    panel = np.zeros((130, 700, 3), dtype=np.uint8)
    cv2.putText(
        panel,
        "Active: blur={}  Canny=({}, {})".format(
            config.blur_kernel, config.canny_low, config.canny_high
        ),
        (18, 82),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (235, 235, 235),
        1,
        cv2.LINE_AA,
    )
    color = (80, 220, 80) if result.status == ScanStatus.SUCCESS else (0, 190, 255)
    cv2.putText(
        panel,
        "Status: {}".format(result.status.value),
        (18, 113),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        color,
        1,
        cv2.LINE_AA,
    )
    return panel


def _safe_stem(value: str) -> str:
    cleaned = re.sub(r"[^\w-]+", "_", value, flags=re.UNICODE).strip("_")
    return cleaned or "scan"


def save_unique_result(
    image: np.ndarray,
    output_dir: Path,
    source_stem: str,
    timestamp: Optional[datetime] = None,
) -> Path:
    """Save a full-resolution result to a collision-free PNG filename."""

    validate_image(image)
    moment = timestamp or datetime.now()
    prefix = "scanned_{}_{}".format(_safe_stem(source_stem), moment.strftime("%Y%m%d_%H%M%S"))
    output_dir = Path(output_dir)
    candidate = output_dir / "{}.png".format(prefix)
    suffix = 1
    while candidate.exists():
        candidate = output_dir / "{}_{:03d}.png".format(prefix, suffix)
        suffix += 1
    return save_image(candidate, image)


def _noop(_value: int) -> None:
    """OpenCV trackbar callback; polling performs the actual update."""


def _create_windows(config: ScannerConfig) -> None:
    for name in (
        WINDOW_ORIGINAL,
        WINDOW_PREPROCESSED,
        WINDOW_EDGES,
        WINDOW_CONTOURS,
        WINDOW_RESULT,
        WINDOW_CONTROLS,
    ):
        cv2.namedWindow(name, cv2.WINDOW_NORMAL)
    cv2.createTrackbar(TRACKBAR_BLUR, WINDOW_CONTROLS, config.blur_kernel, 31, _noop)
    cv2.createTrackbar(TRACKBAR_CANNY_LOW, WINDOW_CONTROLS, config.canny_low, 255, _noop)
    cv2.createTrackbar(TRACKBAR_CANNY_HIGH, WINDOW_CONTROLS, config.canny_high, 255, _noop)


def _show_stages(result: ScanResult, config: ScannerConfig) -> None:
    stages = result.stages
    if stages.original is not None:
        cv2.imshow(WINDOW_ORIGINAL, fit_for_display(stages.original))
    if stages.blurred is not None:
        cv2.imshow(WINDOW_PREPROCESSED, fit_for_display(stages.blurred))
    if stages.edges is not None:
        cv2.imshow(WINDOW_EDGES, fit_for_display(stages.edges))
    contour_view = stages.contour_overlay if stages.contour_overlay is not None else _status_panel(result)
    cv2.imshow(WINDOW_CONTOURS, fit_for_display(contour_view))
    result_view = stages.final if stages.final is not None else _status_panel(result)
    cv2.imshow(WINDOW_RESULT, fit_for_display(result_view))
    cv2.imshow(WINDOW_CONTROLS, _control_panel(config, result))


def run_interactive_scanner(
    image_path: Path,
    base_config: ScannerConfig,
    output_dir: Path,
    max_frames: Optional[int] = None,
) -> InteractiveRunSummary:
    """Run the desktop event loop until Q/ESC and always release all windows."""

    image_path = Path(image_path)
    if max_frames is not None and max_frames <= 0:
        raise ValueError("max_frames must be positive when provided")
    original = load_image(image_path)
    base_config.validate()
    result = scan_image(original, base_config)
    active_signature: Optional[Tuple[int, int, int]] = None
    recalculation_count = 0
    frame_count = 0
    saved_path: Optional[Path] = None
    try:
        try:
            _create_windows(base_config)
        except cv2.error as exc:
            raise GuiUnavailableError(
                "OpenCV GUI is unavailable; use --scan-image for headless processing: {}".format(exc)
            ) from exc

        while True:
            raw_values = (
                cv2.getTrackbarPos(TRACKBAR_BLUR, WINDOW_CONTROLS),
                cv2.getTrackbarPos(TRACKBAR_CANNY_LOW, WINDOW_CONTROLS),
                cv2.getTrackbarPos(TRACKBAR_CANNY_HIGH, WINDOW_CONTROLS),
            )
            config = config_from_trackbar(base_config, *raw_values)
            signature = (config.blur_kernel, config.canny_low, config.canny_high)
            if signature != active_signature:
                result = scan_image(original, config)
                active_signature = signature
                recalculation_count += 1
            _show_stages(result, config)

            key = cv2.waitKey(30) & 0xFF
            if key in (ord("q"), ord("Q"), 27):
                break
            if key in (ord("s"), ord("S")):
                if result.status == ScanStatus.SUCCESS and result.stages.final is not None:
                    saved_path = save_unique_result(
                        result.stages.final,
                        output_dir,
                        image_path.stem,
                    )
                    print("Saved full-resolution scan: {}".format(saved_path))
                else:
                    print("Nothing saved: current status is {}".format(result.status.value))
            frame_count += 1
            if max_frames is not None and frame_count >= max_frames:
                break
        return InteractiveRunSummary(
            recalculation_count=recalculation_count,
            last_status=result.status,
            saved_path=saved_path,
        )
    finally:
        try:
            cv2.destroyAllWindows()
        except cv2.error:
            # Headless OpenCV builds can lack both window creation and cleanup.
            pass

