"""Tests for loading, preprocessing stages, and parameter boundaries."""

import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from document_scanner.config import ScannerConfig  # noqa: E402
from document_scanner.image_io import load_image, save_image  # noqa: E402
from document_scanner.preprocessing import (  # noqa: E402
    canny_edges,
    gaussian_blur,
    preprocess_image,
    to_grayscale,
)


class PreprocessingTest(unittest.TestCase):
    def setUp(self) -> None:
        self.color = np.zeros((80, 120, 3), dtype=np.uint8)
        cv2.rectangle(self.color, (20, 15), (100, 65), (255, 255, 255), thickness=3)

    def test_pipeline_returns_all_stages_without_mutation(self) -> None:
        original = self.color.copy()
        result = preprocess_image(self.color, ScannerConfig())
        np.testing.assert_array_equal(self.color, original)
        self.assertEqual(result.original.shape, (80, 120, 3))
        for stage in (result.grayscale, result.blurred, result.edges):
            self.assertEqual(stage.shape, (80, 120))
            self.assertEqual(stage.dtype, np.uint8)
        self.assertGreater(np.count_nonzero(result.edges), 0)

    def test_grayscale_input_is_copied(self) -> None:
        gray = np.zeros((4, 5), dtype=np.uint8)
        converted = to_grayscale(gray)
        self.assertIsNot(converted, gray)
        np.testing.assert_array_equal(converted, gray)

    def test_bgra_input_is_supported(self) -> None:
        bgra = np.zeros((4, 5, 4), dtype=np.uint8)
        self.assertEqual(to_grayscale(bgra).shape, (4, 5))

    def test_zero_and_even_blur_kernels_are_rejected(self) -> None:
        gray = np.zeros((5, 5), dtype=np.uint8)
        for kernel in (0, 2, -1):
            with self.subTest(kernel=kernel), self.assertRaises(ValueError):
                gaussian_blur(gray, kernel)

    def test_reversed_or_equal_canny_thresholds_are_rejected(self) -> None:
        gray = np.zeros((5, 5), dtype=np.uint8)
        for low, high in ((150, 50), (50, 50), (-1, 50), (0, 256)):
            with self.subTest(low=low, high=high), self.assertRaises(ValueError):
                canny_edges(gray, low, high)

    def test_empty_and_unsupported_images_are_rejected(self) -> None:
        for image in (
            np.array([], dtype=np.uint8),
            np.zeros((2, 2, 2), dtype=np.uint8),
            np.zeros((2, 2, 3), dtype=np.float32),
        ):
            with self.subTest(shape=image.shape, dtype=image.dtype), self.assertRaises(ValueError):
                preprocess_image(image, ScannerConfig())

    def test_unicode_path_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "한글 테스트.png"
            save_image(path, self.color)
            loaded = load_image(path)
            np.testing.assert_array_equal(loaded, self.color)

    def test_missing_and_unsupported_paths_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            load_image(Path("missing.png"))
        with self.assertRaises(ValueError):
            load_image(Path("unsupported.gif"))

    def test_corrupted_supported_image_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "손상 이미지.png"
            path.write_bytes(b"this is not a PNG")
            with self.assertRaisesRegex(ValueError, "could not decode"):
                load_image(path)


if __name__ == "__main__":
    unittest.main()
