"""Tests for Phase 08 optional convolution, PDF, and webcam features."""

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
from document_scanner.convolution import (  # noqa: E402
    benchmark_gaussian_methods,
    default_gaussian_sigma,
    gaussian_blur_loop,
    gaussian_blur_vectorized,
    gaussian_kernel,
)
from document_scanner.image_io import save_image  # noqa: E402
from document_scanner.pdf_export import export_images_to_pdf, inspect_generated_pdf  # noqa: E402
from document_scanner.models import ScanStatus  # noqa: E402
from document_scanner.webcam import (  # noqa: E402
    WebcamUnavailableError,
    run_webcam_scanner,
)


class GaussianConvolutionTest(unittest.TestCase):
    def test_kernel_is_normalized_and_symmetric(self) -> None:
        kernel = gaussian_kernel(5)
        self.assertEqual(kernel.shape, (5, 5))
        self.assertAlmostEqual(float(kernel.sum()), 1.0, places=12)
        np.testing.assert_allclose(kernel, np.flip(kernel), atol=1e-12)
        with self.assertRaises(ValueError):
            gaussian_kernel(4)

    def test_loop_and_vectorized_match_opencv_with_rounding_tolerance(self) -> None:
        random = np.random.default_rng(2026)
        gray = random.integers(0, 256, size=(23, 31), dtype=np.uint8)
        sigma = default_gaussian_sigma(5)
        loop = gaussian_blur_loop(gray, 5, sigma)
        vectorized = gaussian_blur_vectorized(gray, 5, sigma)
        opencv = cv2.GaussianBlur(
            gray, (5, 5), sigmaX=sigma, borderType=cv2.BORDER_DEFAULT
        )
        np.testing.assert_array_equal(loop, vectorized)
        self.assertLessEqual(
            int(np.abs(vectorized.astype(np.int16) - opencv.astype(np.int16)).max()),
            1,
        )

    def test_benchmark_uses_same_input_and_reports_agreement(self) -> None:
        image = np.tile(np.arange(64, dtype=np.uint8), (48, 1))
        payload = benchmark_gaussian_methods(image, kernel_size=3, repeats=1, max_dimension=32)
        self.assertEqual(payload["input_shape"], [24, 32])
        self.assertTrue(payload["agreement"]["loop_equals_vectorized"])
        self.assertLessEqual(payload["agreement"]["opencv_max_absolute_error"], 1)
        self.assertEqual(set(payload["median_ms"]), {"numpy_loop", "numpy_vectorized", "opencv"})


class PdfExportTest(unittest.TestCase):
    def test_multipage_pdf_opens_and_auto_orients_each_page(self) -> None:
        portrait = np.full((200, 100, 3), (20, 80, 220), dtype=np.uint8)
        landscape = np.full((100, 200), 230, dtype=np.uint8)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            portrait_path = save_image(root / "portrait.png", portrait)
            landscape_path = save_image(root / "landscape.png", landscape)
            output = export_images_to_pdf(
                [portrait_path, landscape_path],
                root / "scans.pdf",
                orientation="auto",
                margin_mm=12.0,
                dpi=72,
            )
            self.assertTrue(output.is_file())
            page_sizes = inspect_generated_pdf(output)
            self.assertEqual(len(page_sizes), 2)
            self.assertLess(page_sizes[0][0], page_sizes[0][1])
            self.assertGreater(page_sizes[1][0], page_sizes[1][1])

    def test_pdf_rejects_empty_inputs_and_invalid_margin(self) -> None:
        with self.assertRaises(ValueError):
            export_images_to_pdf([], Path("empty.pdf"))
        with tempfile.TemporaryDirectory() as directory:
            source = save_image(Path(directory) / "source.png", np.zeros((10, 10), dtype=np.uint8))
            with self.assertRaises(ValueError):
                export_images_to_pdf([source], Path(directory) / "bad.pdf", margin_mm=500.0)


class FakeCapture:
    def __init__(self, frames, opened: bool = True) -> None:
        self.frames = list(frames)
        self.opened = opened
        self.released = False

    def isOpened(self) -> bool:
        return self.opened

    def read(self):
        if not self.frames:
            return False, None
        return True, self.frames.pop(0).copy()

    def release(self) -> None:
        self.released = True


class WebcamTest(unittest.TestCase):
    @staticmethod
    def document_frame() -> np.ndarray:
        frame = np.zeros((300, 400, 3), dtype=np.uint8)
        corners = np.array([[50, 35], [350, 35], [350, 265], [50, 265]], dtype=np.int32)
        cv2.fillConvexPoly(frame, corners, (255, 255, 255))
        cv2.rectangle(frame, (100, 90), (300, 210), (20, 20, 20), 4)
        return frame

    def test_mock_camera_saves_and_releases_resources(self) -> None:
        fake = FakeCapture([self.document_frame(), self.document_frame()])
        keys = iter((ord("s"), ord("q")))
        with tempfile.TemporaryDirectory() as directory:
            with (
                patch("document_scanner.webcam.cv2.imshow") as show,
                patch("document_scanner.webcam.cv2.waitKey", side_effect=lambda _delay: next(keys)),
                patch("document_scanner.webcam.cv2.destroyAllWindows") as destroy,
            ):
                summary = run_webcam_scanner(
                    0,
                    ScannerConfig(),
                    Path(directory),
                    capture_factory=lambda _index: fake,
                )
            self.assertEqual(summary.frames_processed, 2)
            self.assertEqual(summary.captures_saved, 1)
            self.assertEqual(summary.last_status, ScanStatus.SUCCESS)
            self.assertIsNotNone(summary.last_saved_path)
            self.assertEqual(show.call_count, 2)
            self.assertTrue(fake.released)
            destroy.assert_called_once()

    def test_unavailable_camera_has_clear_error_and_releases(self) -> None:
        fake = FakeCapture([], opened=False)
        with patch("document_scanner.webcam.cv2.destroyAllWindows"):
            with self.assertRaisesRegex(WebcamUnavailableError, "could not be opened"):
                run_webcam_scanner(
                    3,
                    ScannerConfig(),
                    Path("unused"),
                    capture_factory=lambda _index: fake,
                )
        self.assertTrue(fake.released)


if __name__ == "__main__":
    unittest.main()
