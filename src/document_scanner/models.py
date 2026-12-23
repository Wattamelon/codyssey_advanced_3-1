"""Data contracts exchanged between scanner modules."""

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional

import numpy as np


class ScanStatus(str, Enum):
    """Outcome of a scan attempt."""

    SUCCESS = "success"
    DOCUMENT_NOT_FOUND = "document_not_found"
    INVALID_INPUT = "invalid_input"
    PROCESSING_ERROR = "processing_error"


@dataclass
class PipelineStages:
    """Images produced at each pipeline stage.

    Each populated stage is a uint8 NumPy image. Later stages remain ``None``
    when the document is not found or processing stops early.
    """

    original: Optional[np.ndarray]
    grayscale: Optional[np.ndarray] = None
    blurred: Optional[np.ndarray] = None
    edges: Optional[np.ndarray] = None
    contour_overlay: Optional[np.ndarray] = None
    warped: Optional[np.ndarray] = None
    final: Optional[np.ndarray] = None


@dataclass
class ScanResult:
    """Stable result returned by the complete pipeline."""

    status: ScanStatus
    stages: PipelineStages
    corners: Optional[np.ndarray] = None
    output_path: Optional[Path] = None
    message: str = ""

