"""Unit tests for deterministic EDA calculations."""

import sys
import unittest
from pathlib import Path

import numpy as np


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from document_scanner.eda import compute_statistics, to_grayscale  # noqa: E402


class EdaCalculationTest(unittest.TestCase):
    def test_bgr_to_grayscale_uses_luminance_weights(self) -> None:
        image = np.array([[[0, 0, 255], [0, 255, 0], [255, 0, 0]]], dtype=np.uint8)
        original = image.copy()
        gray = to_grayscale(image)
        np.testing.assert_array_equal(gray, np.array([[76, 150, 29]], dtype=np.uint8))
        np.testing.assert_array_equal(image, original)

    def test_grayscale_input_is_copied(self) -> None:
        image = np.array([[0, 255]], dtype=np.uint8)
        gray = to_grayscale(image)
        self.assertIsNot(gray, image)
        np.testing.assert_array_equal(gray, image)

    def test_histogram_and_ratios(self) -> None:
        gray = np.array([[0, 63], [64, 255]], dtype=np.uint8)
        stats, histogram = compute_statistics(gray)
        self.assertEqual(int(histogram.sum()), 4)
        self.assertEqual(int(histogram[0]), 1)
        self.assertEqual(int(histogram[63]), 1)
        self.assertEqual(int(histogram[64]), 1)
        self.assertEqual(int(histogram[255]), 1)
        self.assertEqual(stats["dark_pixel_ratio"], 0.5)
        self.assertEqual(stats["bright_pixel_ratio"], 0.25)

    def test_empty_image_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            compute_statistics(np.array([], dtype=np.uint8))

    def test_non_uint8_image_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            to_grayscale(np.zeros((2, 2, 3), dtype=np.float32))

    def test_unsupported_channel_count_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            to_grayscale(np.zeros((2, 2, 2), dtype=np.uint8))


if __name__ == "__main__":
    unittest.main()

