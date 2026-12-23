"""Smoke tests for the Phase 00 package contracts."""

import sys
import unittest
import copy
import json
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import document_scanner  # noqa: E402
from document_scanner import (  # noqa: E402
    detection,
    dataset,
    evaluation,
    geometry,
    image_io,
    pipeline,
    postprocessing,
    preprocessing,
)
from document_scanner.cli import DEFAULT_DATASET_DIR  # noqa: E402
from document_scanner.config import ScannerConfig  # noqa: E402


class PackageSmokeTest(unittest.TestCase):
    def test_package_exports_version(self) -> None:
        self.assertEqual(document_scanner.__version__, "0.1.0")

    def test_stage_modules_import(self) -> None:
        modules = (
            image_io,
            dataset,
            preprocessing,
            detection,
            geometry,
            postprocessing,
            pipeline,
            evaluation,
        )
        self.assertTrue(all(module.__doc__ for module in modules))

    def test_default_config_is_valid(self) -> None:
        ScannerConfig().validate()

    def test_invalid_even_blur_kernel_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ScannerConfig(blur_kernel=4).validate()

    def test_standard_dataset_contains_twenty_png_files(self) -> None:
        png_files = list(DEFAULT_DATASET_DIR.glob("*.png"))
        self.assertEqual(len(png_files), 20)

    def test_dataset_metadata_is_valid(self) -> None:
        metadata_path = SRC_DIR.parents[0] / "data" / "metadata" / "dataset.json"
        report = dataset.validate_metadata(metadata_path, SRC_DIR.parents[0])
        self.assertTrue(report.is_valid, report.format_text())
        self.assertEqual(report.total_records, 20)
        self.assertEqual(report.group_counts, dataset.EXPECTED_GROUP_COUNTS)

    def test_duplicate_metadata_id_is_rejected(self) -> None:
        project_root = SRC_DIR.parents[0]
        metadata_path = project_root / "data" / "metadata" / "dataset.json"
        with metadata_path.open("r", encoding="utf-8") as stream:
            payload = json.load(stream)
        modified = copy.deepcopy(payload)
        modified["records"][1]["id"] = modified["records"][0]["id"]
        report = dataset.validate_payload(modified, project_root, metadata_path)
        self.assertFalse(report.is_valid)
        self.assertTrue(any("duplicate id" in error for error in report.errors))


if __name__ == "__main__":
    unittest.main()

