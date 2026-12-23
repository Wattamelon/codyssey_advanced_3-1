"""Real-time webcam document preview and capture mode."""

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

import cv2

from .config import ScannerConfig
from .gui import fit_for_display, save_unique_result
from .models import ScanStatus
from .pipeline import scan_image


WINDOW_WEBCAM = "Document Scanner - Webcam"


class WebcamUnavailableError(RuntimeError):
    """Raised when a camera or the OpenCV window backend cannot be used."""


@dataclass(frozen=True)
class WebcamRunSummary:
    frames_processed: int
    captures_saved: int
    last_status: ScanStatus
    last_saved_path: Optional[Path]


def run_webcam_scanner(
    camera_index: int,
    config: ScannerConfig,
    output_dir: Path,
    max_frames: Optional[int] = None,
    capture_factory: Optional[Callable[[int], object]] = None,
) -> WebcamRunSummary:
    """Preview detected contours; S saves a rectified scan and Q/ESC exits."""

    if not isinstance(camera_index, int) or isinstance(camera_index, bool) or camera_index < 0:
        raise ValueError("camera_index must be a non-negative integer")
    if max_frames is not None and max_frames <= 0:
        raise ValueError("max_frames must be positive when provided")
    config.validate()
    factory = capture_factory or cv2.VideoCapture
    capture = factory(camera_index)
    frames_processed = 0
    captures_saved = 0
    last_status = ScanStatus.DOCUMENT_NOT_FOUND
    last_saved_path: Optional[Path] = None
    try:
        if capture is None or not capture.isOpened():
            raise WebcamUnavailableError(
                "camera {} could not be opened; check the device index and camera permission".format(
                    camera_index
                )
            )
        while True:
            available, frame = capture.read()
            if not available or frame is None:
                raise WebcamUnavailableError(
                    "camera {} opened but did not return a frame".format(camera_index)
                )
            result = scan_image(frame, config)
            last_status = result.status
            preview = (
                result.stages.contour_overlay
                if result.stages.contour_overlay is not None
                else frame.copy()
            )
            color = (80, 220, 80) if result.status == ScanStatus.SUCCESS else (0, 190, 255)
            cv2.putText(
                preview,
                "{} | S: save  Q/ESC: quit".format(result.status.value),
                (16, 32),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                color,
                2,
                cv2.LINE_AA,
            )
            try:
                cv2.imshow(WINDOW_WEBCAM, fit_for_display(preview))
                key = cv2.waitKey(1) & 0xFF
            except cv2.error as exc:
                raise WebcamUnavailableError(
                    "OpenCV GUI is unavailable for webcam preview: {}".format(exc)
                ) from exc
            frames_processed += 1
            if key in (ord("s"), ord("S")):
                if result.status == ScanStatus.SUCCESS and result.stages.final is not None:
                    last_saved_path = save_unique_result(
                        result.stages.final, output_dir, "webcam"
                    )
                    captures_saved += 1
                    print("Saved webcam scan: {}".format(last_saved_path))
                else:
                    print("Nothing saved: current status is {}".format(result.status.value))
            if key in (ord("q"), ord("Q"), 27):
                break
            if max_frames is not None and frames_processed >= max_frames:
                break
        return WebcamRunSummary(
            frames_processed=frames_processed,
            captures_saved=captures_saved,
            last_status=last_status,
            last_saved_path=last_saved_path,
        )
    finally:
        if capture is not None:
            capture.release()
        try:
            cv2.destroyAllWindows()
        except cv2.error:
            pass
