"""Tests for strict evaluation labels and summaries."""

import sys
import unittest
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from document_scanner.evaluation import summarize_labels  # noqa: E402


class EvaluationSummaryTest(unittest.TestCase):
    def test_partial_counts_as_official_failure(self) -> None:
        records = []
        groups = ["simple", "shadow", "steep_angle", "complex_background"]
        labels = ["success", "partial", "failure", "success", "failure"]
        for group in groups:
            for label in labels:
                records.append({"evaluation_group": group, "human_label": label})
        summaries = summarize_labels(records)
        overall = summaries[0]
        self.assertEqual(overall["test_count"], 20)
        self.assertEqual(overall["success"], 8)
        self.assertEqual(overall["partial"], 4)
        self.assertEqual(overall["failure"], 8)
        self.assertEqual(overall["official_failure"], 12)
        self.assertEqual(overall["success_rate_percent"], 40.0)
        for group in summaries[1:]:
            self.assertEqual(group["test_count"], 5)
            self.assertEqual(group["official_failure"], 3)

    def test_unreviewed_records_are_excluded_from_rate_denominator(self) -> None:
        records = [
            {"evaluation_group": "simple", "human_label": "success"},
            {"evaluation_group": "simple", "human_label": "unreviewed"},
        ]
        summary = summarize_labels(records)[0]
        self.assertEqual(summary["reviewed_count"], 1)
        self.assertEqual(summary["success_rate_percent"], 100.0)


if __name__ == "__main__":
    unittest.main()
