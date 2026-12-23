"""Direct corner ordering and perspective transformation with NumPy/OpenCV."""

from typing import Tuple

import cv2
import numpy as np

from .image_io import validate_image


def _polygon_area(points: np.ndarray) -> float:
    x = points[:, 0]
    y = points[:, 1]
    return 0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def _is_strictly_convex(points: np.ndarray) -> bool:
    crosses = []
    for index in range(4):
        first = points[(index + 1) % 4] - points[index]
        second = points[(index + 2) % 4] - points[(index + 1) % 4]
        crosses.append(float(first[0] * second[1] - first[1] * second[0]))
    return all(value > 1e-5 for value in crosses) or all(value < -1e-5 for value in crosses)


def order_points(points: np.ndarray) -> np.ndarray:
    """Order four points as top-left, top-right, bottom-right, bottom-left.

    The implementation is independent of external geometry libraries. Points
    are sorted by their angle around the centroid (clockwise in image
    coordinates), then the cycle starts at the smallest x+y value. A y/x
    tie-break makes symmetric diamond cases deterministic.
    """

    values = np.asarray(points, dtype=np.float32)
    if values.shape != (4, 2):
        raise ValueError("points must have shape (4, 2)")
    if not np.isfinite(values).all():
        raise ValueError("points must contain only finite values")
    if np.unique(values, axis=0).shape[0] != 4:
        raise ValueError("points must contain four unique coordinates")

    center = values.mean(axis=0)
    angles = np.arctan2(values[:, 1] - center[1], values[:, 0] - center[0])
    cycle = values[np.argsort(angles, kind="stable")]
    sums = cycle[:, 0] + cycle[:, 1]
    minimum = float(sums.min())
    tied = np.flatnonzero(np.isclose(sums, minimum, rtol=0.0, atol=1e-5))
    if len(tied) == 1:
        start = int(tied[0])
    else:
        start = int(min(tied, key=lambda index: (cycle[index, 1], cycle[index, 0])))
    ordered = np.roll(cycle, -start, axis=0).astype(np.float32)
    if _polygon_area(ordered) <= 1.0:
        raise ValueError("points form a degenerate quadrilateral")
    if not _is_strictly_convex(ordered):
        raise ValueError("points must form a strictly convex quadrilateral")
    return ordered


def compute_output_size(ordered_points: np.ndarray) -> Tuple[int, int]:
    """Compute output width/height from the longest opposite side distances."""

    points = order_points(ordered_points)
    top = np.linalg.norm(points[1] - points[0])
    bottom = np.linalg.norm(points[2] - points[3])
    right = np.linalg.norm(points[2] - points[1])
    left = np.linalg.norm(points[3] - points[0])
    width = int(round(max(top, bottom))) + 1
    height = int(round(max(left, right))) + 1
    if width < 2 or height < 2:
        raise ValueError("perspective output is too small: {}x{}".format(width, height))
    return width, height


def warp_document(image: np.ndarray, points: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Rectify a document and return ``(warped_image, ordered_points)``."""

    validate_image(image)
    ordered = order_points(points)
    width, height = compute_output_size(ordered)
    destination = np.array(
        [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]],
        dtype=np.float32,
    )
    matrix = cv2.getPerspectiveTransform(ordered, destination)
    if not np.isfinite(matrix).all():
        raise ValueError("perspective transform matrix is not finite")
    warped = cv2.warpPerspective(image, matrix, (width, height))
    if warped is None or warped.size == 0:
        raise ValueError("perspective transform produced an empty image")
    return warped, ordered

