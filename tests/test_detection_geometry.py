"""Tests for document contour detection and perspective geometry."""

import itertools
import sys
import unittest
from pathlib import Path

import cv2
import numpy as np


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from document_scanner.config import ScannerConfig  # noqa: E402
from document_scanner.detection import (  # noqa: E402
    draw_document_overlay,
    find_document_candidate,
)
from document_scanner.geometry import compute_output_size, order_points, warp_document  # noqa: E402
from document_scanner.models import ScanStatus  # noqa: E402
from document_scanner.pipeline import scan_image  # noqa: E402
from document_scanner.postprocessing import adaptive_threshold  # noqa: E402
from document_scanner.preprocessing import preprocess_image  # noqa: E402


class GeometryTest(unittest.TestCase):
    def test_all_point_permutations_have_identical_order(self) -> None:
        expected = np.array([[20, 10], [110, 20], [100, 80], [10, 70]], dtype=np.float32)
        for permutation in itertools.permutations(expected.tolist()):
            with self.subTest(permutation=permutation):
                np.testing.assert_array_equal(order_points(np.array(permutation)), expected)

    def test_symmetric_diamond_uses_deterministic_tie_break(self) -> None:
        points = np.array([[0, 50], [50, 100], [100, 50], [50, 0]], dtype=np.float32)
        expected = np.array([[50, 0], [100, 50], [50, 100], [0, 50]], dtype=np.float32)
        for permutation in itertools.permutations(points.tolist()):
            np.testing.assert_array_equal(order_points(np.array(permutation)), expected)

    def test_duplicate_and_collinear_points_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            order_points(np.array([[0, 0], [1, 0], [1, 0], [0, 1]], dtype=np.float32))
        with self.assertRaises(ValueError):
            order_points(np.array([[0, 0], [1, 0], [2, 0], [3, 0]], dtype=np.float32))
        with self.assertRaises(ValueError):
            order_points(np.array([[0, 0], [10, 0], [0, 10], [2, 2]], dtype=np.float32))

    def test_output_size_preserves_pixel_endpoints(self) -> None:
        points = np.array([[10, 20], [209, 20], [209, 119], [10, 119]], dtype=np.float32)
        self.assertEqual(compute_output_size(points), (200, 100))

    def test_output_size_preserves_landscape_and_portrait_orientation(self) -> None:
        landscape = np.array([[20, 30], [319, 30], [319, 129], [20, 129]], dtype=np.float32)
        portrait = np.array([[30, 20], [129, 20], [129, 319], [30, 319]], dtype=np.float32)
        self.assertEqual(compute_output_size(landscape), (300, 100))
        self.assertEqual(compute_output_size(portrait), (100, 300))

    def test_output_size_uses_longer_opposite_sides_under_strong_perspective(self) -> None:
        points = np.array([[100, 20], [220, 45], [300, 340], [20, 340]], dtype=np.float32)
        width, height = compute_output_size(points)
        self.assertEqual(width, 281)
        self.assertGreater(height, 300)

    def test_warp_returns_ordered_points_and_expected_shape(self) -> None:
        image = np.zeros((140, 240, 3), dtype=np.uint8)
        image[20:120, 10:210] = 255
        points = np.array([[209, 119], [10, 20], [10, 119], [209, 20]], dtype=np.float32)
        warped, ordered = warp_document(image, points)
        self.assertEqual(warped.shape, (100, 200, 3))
        np.testing.assert_array_equal(
            ordered,
            np.array([[10, 20], [209, 20], [209, 119], [10, 119]], dtype=np.float32),
        )


class DetectionAndPipelineTest(unittest.TestCase):
    @staticmethod
    def synthetic_document() -> np.ndarray:
        image = np.zeros((400, 500, 3), dtype=np.uint8)
        corners = np.array([[80, 60], [420, 40], [450, 330], [50, 350]], dtype=np.int32)
        cv2.fillConvexPoly(image, corners, (245, 245, 245))
        cv2.rectangle(image, (130, 120), (370, 280), (30, 30, 30), thickness=4)
        cv2.putText(image, "TEST", (170, 210), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (20, 20, 20), 3)
        return image

    def test_largest_document_quadrilateral_is_detected(self) -> None:
        image = self.synthetic_document()
        stages = preprocess_image(image, ScannerConfig())
        candidate = find_document_candidate(stages.edges, 0.10, 0.02)
        self.assertIsNotNone(candidate)
        assert candidate is not None
        self.assertGreater(candidate.area_ratio, 0.45)
        self.assertEqual(candidate.corners.shape, (4, 2))
        overlay = draw_document_overlay(image, candidate.corners)
        self.assertEqual(overlay.shape, image.shape)
        self.assertGreater(np.count_nonzero(overlay[:, :, 2] > overlay[:, :, 1]), 0)

    def test_complete_pipeline_succeeds_on_synthetic_document(self) -> None:
        result = scan_image(self.synthetic_document(), ScannerConfig())
        self.assertEqual(result.status, ScanStatus.SUCCESS, result.message)
        self.assertIsNotNone(result.corners)
        self.assertIsNotNone(result.stages.contour_overlay)
        self.assertIsNotNone(result.stages.warped)
        self.assertIsNotNone(result.stages.final)
        assert result.stages.final is not None
        self.assertTrue(set(np.unique(result.stages.final)).issubset({0, 255}))

    def test_blank_image_returns_document_not_found(self) -> None:
        blank = np.zeros((200, 300, 3), dtype=np.uint8)
        result = scan_image(blank, ScannerConfig())
        self.assertEqual(result.status, ScanStatus.DOCUMENT_NOT_FOUND)
        self.assertIsNone(result.stages.warped)
        self.assertIsNone(result.stages.final)

    def test_adaptive_threshold_validates_block_size(self) -> None:
        image = np.full((20, 30), 127, dtype=np.uint8)
        for block_size in (0, 2, 21):
            with self.subTest(block_size=block_size), self.assertRaises(ValueError):
                adaptive_threshold(image, block_size, 10.0)


if __name__ == "__main__":
    unittest.main()
