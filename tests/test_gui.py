"""Headless tests for interactive scanner logic and lifecycle."""

from datetime import datetime
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import cv2
import numpy as np


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from document_scanner.config import ScannerConfig  # noqa: E402
from document_scanner.gui import (  # noqa: E402
    TRACKBAR_BLUR,
    TRACKBAR_CANNY_HIGH,
    TRACKBAR_CANNY_LOW,
    config_from_trackbar,
    fit_for_display,
    normalize_trackbar_values,
    run_interactive_scanner,
    save_unique_result,
)
from document_scanner.image_io import load_image, save_image  # noqa: E402


class GuiLogicTest(unittest.TestCase):
    def test_trackbar_values_are_normalized(self) -> None:
        self.assertEqual(normalize_trackbar_values(0, 200, 100), (1, 200, 201))
        self.assertEqual(normalize_trackbar_values(30, 255, 0), (31, 254, 255))
        self.assertEqual(normalize_trackbar_values(6, -1, 999), (7, 0, 255))

    def test_trackbar_config_preserves_other_parameters(self) -> None:
        base = ScannerConfig(min_contour_area_ratio=0.25, polygon_epsilon_ratio=0.04)
        config = config_from_trackbar(base, 8, 40, 120)
        self.assertEqual(config.blur_kernel, 9)
        self.assertEqual(config.canny_low, 40)
        self.assertEqual(config.canny_high, 120)
        self.assertEqual(config.min_contour_area_ratio, 0.25)
        self.assertEqual(config.polygon_epsilon_ratio, 0.04)

    def test_display_copy_preserves_aspect_ratio_and_source(self) -> None:
        image = np.zeros((1000, 2000, 3), dtype=np.uint8)
        display = fit_for_display(image, max_width=500, max_height=500)
        self.assertEqual(display.shape, (250, 500, 3))
        self.assertEqual(image.shape, (1000, 2000, 3))

    def test_unique_save_avoids_overwrite_and_round_trips(self) -> None:
        image = np.full((30, 40), 255, dtype=np.uint8)
        moment = datetime(2026, 12, 22, 12, 34, 56)
        with tempfile.TemporaryDirectory() as directory:
            first = save_unique_result(image, Path(directory), "한글 문서", moment)
            second = save_unique_result(image, Path(directory), "한글 문서", moment)
            self.assertNotEqual(first, second)
            self.assertTrue(second.stem.endswith("_001"))
            np.testing.assert_array_equal(load_image(first), image)
            np.testing.assert_array_equal(load_image(second), image)

    def test_mocked_event_loop_recalculates_and_cleans_up(self) -> None:
        image = np.zeros((240, 320, 3), dtype=np.uint8)
        corners = np.array([[40, 30], [280, 30], [280, 210], [40, 210]], dtype=np.int32)
        cv2.fillConvexPoly(image, corners, (255, 255, 255))
        positions = {
            TRACKBAR_BLUR: 5,
            TRACKBAR_CANNY_LOW: 50,
            TRACKBAR_CANNY_HIGH: 150,
        }
        key_calls = 0

        def next_key(_delay: int) -> int:
            nonlocal key_calls
            key_calls += 1
            if key_calls == 1:
                positions[TRACKBAR_BLUR] = 7
                positions[TRACKBAR_CANNY_LOW] = 40
                positions[TRACKBAR_CANNY_HIGH] = 120
                return ord("s")
            return ord("q")

        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.png"
            save_image(source, image)
            with (
                patch("document_scanner.gui.cv2.namedWindow"),
                patch("document_scanner.gui.cv2.createTrackbar"),
                patch("document_scanner.gui.cv2.getTrackbarPos", side_effect=lambda name, _window: positions[name]),
                patch("document_scanner.gui.cv2.imshow") as show,
                patch("document_scanner.gui.cv2.waitKey", side_effect=next_key),
                patch("document_scanner.gui.cv2.destroyAllWindows") as destroy,
            ):
                summary = run_interactive_scanner(source, ScannerConfig(), Path(directory) / "saved")
            self.assertEqual(summary.recalculation_count, 2)
            self.assertGreaterEqual(show.call_count, 12)
            self.assertIsNotNone(summary.saved_path)
            assert summary.saved_path is not None
            self.assertTrue(summary.saved_path.is_file())
            destroy.assert_called_once()


if __name__ == "__main__":
    unittest.main()
