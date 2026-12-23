"""Contour extraction and four-corner document candidate detection."""

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

from .image_io import validate_image


@dataclass(frozen=True)
class DocumentCandidate:
    """A convex four-corner contour selected as the document boundary."""

    contour: np.ndarray
    corners: np.ndarray
    area: float
    area_ratio: float
    perimeter: float


def find_document_candidate(
    edges: np.ndarray,
    min_area_ratio: float,
    epsilon_ratio: float,
) -> Optional[DocumentCandidate]:
    """Return the largest qualifying convex quadrilateral or ``None``.

    Contours are considered in descending area order. This makes the selection
    deterministic and favors the outer document boundary over text and table
    cells inside the document.
    """

    validate_image(edges)
    if edges.ndim != 2:
        raise ValueError("document detection expects a two-dimensional edge image")
    if not 0.0 < min_area_ratio <= 1.0:
        raise ValueError("min_area_ratio must be in (0, 1]")
    if not 0.0 < epsilon_ratio < 1.0:
        raise ValueError("epsilon_ratio must be in (0, 1)")

    image_area = float(edges.shape[0] * edges.shape[1])
    minimum_area = image_area * min_area_ratio
    closed_edges = cv2.morphologyEx(
        edges,
        cv2.MORPH_CLOSE,
        np.ones((3, 3), dtype=np.uint8),
    )
    contours, _ = cv2.findContours(closed_edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    for contour in sorted(contours, key=cv2.contourArea, reverse=True):
        area = float(cv2.contourArea(contour))
        if area < minimum_area:
            break
        perimeter = float(cv2.arcLength(contour, closed=True))
        if perimeter <= 0:
            continue
        approximation = cv2.approxPolyDP(
            contour,
            epsilon=epsilon_ratio * perimeter,
            closed=True,
        )
        if len(approximation) != 4 or not cv2.isContourConvex(approximation):
            continue
        corners = approximation.reshape(4, 2).astype(np.float32)
        if np.unique(corners, axis=0).shape[0] != 4:
            continue
        return DocumentCandidate(
            contour=contour.copy(),
            corners=corners,
            area=area,
            area_ratio=area / image_area,
            perimeter=perimeter,
        )
    return None


def draw_document_overlay(image: np.ndarray, corners: Optional[np.ndarray]) -> np.ndarray:
    """Return a BGR copy with the selected quadrilateral drawn in red."""

    validate_image(image)
    if image.ndim == 2:
        overlay = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    elif image.shape[2] == 4:
        overlay = cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)
    else:
        overlay = image.copy()
    if corners is not None:
        points = np.asarray(corners, dtype=np.float32)
        if points.shape != (4, 2) or not np.isfinite(points).all():
            raise ValueError("corners must be a finite array with shape (4, 2)")
        cv2.polylines(
            overlay,
            [np.rint(points).astype(np.int32).reshape(-1, 1, 2)],
            isClosed=True,
            color=(0, 0, 255),
            thickness=max(2, round(min(image.shape[:2]) / 400)),
            lineType=cv2.LINE_AA,
        )
    return overlay

