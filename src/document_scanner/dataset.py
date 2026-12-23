"""Dataset metadata loading and validation.

This module intentionally uses only the Python standard library so dataset
integrity can be checked before OpenCV is installed.
"""

from collections import Counter
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import struct
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple


SCHEMA_VERSION = "1.0"
EXPECTED_TOTAL = 20
EXPECTED_DIFFICULTY_COUNTS = {"easy": 5, "hard": 15}
EXPECTED_GROUP_COUNTS = {
    "simple": 5,
    "shadow": 5,
    "steep_angle": 5,
    "complex_background": 5,
}
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png"}

REQUIRED_FIELDS = {
    "id",
    "path",
    "source",
    "difficulty",
    "evaluation_group",
    "lighting",
    "shadow",
    "angle_bin",
    "background_complexity",
    "tags",
    "width",
    "height",
    "observation_method",
    "notes",
}

ENUM_FIELDS: Mapping[str, Set[str]] = {
    "source": {"standard_dataset", "self_captured"},
    "difficulty": {"easy", "hard"},
    "evaluation_group": set(EXPECTED_GROUP_COUNTS),
    "lighting": {"uniform", "mixed", "dim", "bright"},
    "shadow": {"none", "mild", "strong"},
    "angle_bin": {"frontal", "under_15", "15_to_45", "over_45"},
    "background_complexity": {"simple", "moderate", "complex"},
    "observation_method": {"visual_review", "capture_record"},
}

ALLOWED_TAGS = {
    "shadow",
    "wrinkled",
    "partial_occlusion",
    "reflection",
    "glare",
    "clutter",
    "patterned_background",
    "cropped_document",
    "collage",
    "strong_perspective",
    "rotated",
    "uneven_lighting",
    "curved_document",
}


@dataclass
class ValidationReport:
    """Machine- and human-readable result of dataset validation."""

    metadata_path: Path
    total_records: int = 0
    group_counts: Dict[str, int] = field(default_factory=dict)
    difficulty_counts: Dict[str, int] = field(default_factory=dict)
    extension_counts: Dict[str, int] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.errors

    def format_text(self) -> str:
        """Render a concise console summary."""

        lines = [
            "Dataset validation: {}".format("PASS" if self.is_valid else "FAIL"),
            "- Metadata: {}".format(self.metadata_path),
            "- Records: {}/{}".format(self.total_records, EXPECTED_TOTAL),
            "- Difficulty: {}".format(_ordered_counts(self.difficulty_counts)),
            "- Evaluation groups: {}".format(_ordered_counts(self.group_counts)),
            "- Extensions: {}".format(_ordered_counts(self.extension_counts)),
        ]
        if self.warnings:
            lines.append("Warnings:")
            lines.extend("  - {}".format(item) for item in self.warnings)
        if self.errors:
            lines.append("Errors:")
            lines.extend("  - {}".format(item) for item in self.errors)
        return "\n".join(lines)


def _ordered_counts(counts: Mapping[str, int]) -> str:
    return ", ".join("{}={}".format(key, counts[key]) for key in sorted(counts))


def load_metadata(metadata_path: Path) -> Dict[str, Any]:
    """Load UTF-8 JSON metadata and require an object at the root."""

    with metadata_path.open("r", encoding="utf-8") as stream:
        payload = json.load(stream)
    if not isinstance(payload, dict):
        raise ValueError("metadata root must be a JSON object")
    return payload


def _resolve_project_path(project_root: Path, raw_path: str) -> Optional[Path]:
    relative = Path(raw_path)
    if relative.is_absolute() or ".." in relative.parts:
        return None
    root = project_root.resolve()
    candidate = (root / relative).resolve()
    try:
        common = Path(os.path.commonpath([str(root), str(candidate)]))
    except ValueError:
        return None
    return candidate if common == root else None


def _png_dimensions(path: Path) -> Optional[Tuple[int, int]]:
    with path.open("rb") as stream:
        header = stream.read(24)
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", header[16:24])


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_payload(
    payload: Mapping[str, Any],
    project_root: Path,
    metadata_path: Path,
) -> ValidationReport:
    """Validate already-loaded metadata against files below ``project_root``."""

    report = ValidationReport(metadata_path=metadata_path)
    if payload.get("schema_version") != SCHEMA_VERSION:
        report.errors.append("schema_version must be {!r}".format(SCHEMA_VERSION))
    if not isinstance(payload.get("dataset_name"), str) or not payload.get("dataset_name"):
        report.errors.append("dataset_name must be a non-empty string")

    records = payload.get("records")
    if not isinstance(records, list):
        report.errors.append("records must be a JSON array")
        return report

    report.total_records = len(records)
    if len(records) != EXPECTED_TOTAL:
        report.errors.append(
            "expected {} records, found {}".format(EXPECTED_TOTAL, len(records))
        )

    seen_ids: Set[str] = set()
    seen_paths: Set[str] = set()
    hashes: Dict[str, str] = {}
    groups: Counter = Counter()
    difficulties: Counter = Counter()
    extensions: Counter = Counter()

    for index, raw_record in enumerate(records, start=1):
        label = "record[{}]".format(index - 1)
        if not isinstance(raw_record, dict):
            report.errors.append("{} must be an object".format(label))
            continue
        record = raw_record
        record_id = record.get("id")
        if isinstance(record_id, str) and record_id:
            label = record_id
            if record_id in seen_ids:
                report.errors.append("{}: duplicate id".format(label))
            seen_ids.add(record_id)
        else:
            report.errors.append("{}: id must be a non-empty string".format(label))

        missing = REQUIRED_FIELDS - set(record)
        unexpected = set(record) - REQUIRED_FIELDS
        if missing:
            report.errors.append("{}: missing fields {}".format(label, sorted(missing)))
        if unexpected:
            report.errors.append("{}: unexpected fields {}".format(label, sorted(unexpected)))

        for field_name, allowed_values in ENUM_FIELDS.items():
            value = record.get(field_name)
            if value not in allowed_values:
                report.errors.append(
                    "{}: invalid {}={!r}".format(label, field_name, value)
                )

        tags = record.get("tags")
        if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
            report.errors.append("{}: tags must be an array of strings".format(label))
        else:
            unknown_tags = set(tags) - ALLOWED_TAGS
            if unknown_tags:
                report.errors.append(
                    "{}: unsupported tags {}".format(label, sorted(unknown_tags))
                )
            if len(tags) != len(set(tags)):
                report.errors.append("{}: tags must not contain duplicates".format(label))

        for size_field in ("width", "height"):
            value = record.get(size_field)
            if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
                report.errors.append("{}: {} must be a positive integer".format(label, size_field))

        group = record.get("evaluation_group")
        difficulty = record.get("difficulty")
        if group in EXPECTED_GROUP_COUNTS:
            groups[group] += 1
        if difficulty in EXPECTED_DIFFICULTY_COUNTS:
            difficulties[difficulty] += 1

        raw_path = record.get("path")
        if not isinstance(raw_path, str) or not raw_path:
            report.errors.append("{}: path must be a non-empty string".format(label))
            continue
        normalized_path = raw_path.replace("\\", "/").casefold()
        if normalized_path in seen_paths:
            report.errors.append("{}: duplicate path {}".format(label, raw_path))
        seen_paths.add(normalized_path)

        candidate = _resolve_project_path(project_root, raw_path)
        if candidate is None:
            report.errors.append("{}: path must be relative and remain inside project root".format(label))
            continue
        extension = candidate.suffix.lower()
        extensions[extension or "<none>"] += 1
        if extension not in SUPPORTED_EXTENSIONS:
            report.errors.append("{}: unsupported extension {}".format(label, extension))
        if not candidate.is_file():
            report.errors.append("{}: file does not exist: {}".format(label, raw_path))
            continue

        try:
            digest = _sha256(candidate)
            if digest in hashes:
                report.errors.append(
                    "{}: file content duplicates {}".format(label, hashes[digest])
                )
            else:
                hashes[digest] = label
            if extension == ".png":
                dimensions = _png_dimensions(candidate)
                if dimensions is None:
                    report.errors.append("{}: invalid PNG signature/header".format(label))
                elif dimensions != (record.get("width"), record.get("height")):
                    report.errors.append(
                        "{}: metadata size {}x{} != file size {}x{}".format(
                            label,
                            record.get("width"),
                            record.get("height"),
                            dimensions[0],
                            dimensions[1],
                        )
                    )
        except OSError as exc:
            report.errors.append("{}: unable to read file: {}".format(label, exc))

    report.group_counts = dict(groups)
    report.difficulty_counts = dict(difficulties)
    report.extension_counts = dict(extensions)

    for group, expected in EXPECTED_GROUP_COUNTS.items():
        actual = groups[group]
        if actual != expected:
            report.errors.append(
                "evaluation_group {}: expected {}, found {}".format(group, expected, actual)
            )
    for difficulty, expected in EXPECTED_DIFFICULTY_COUNTS.items():
        actual = difficulties[difficulty]
        if actual != expected:
            report.errors.append(
                "difficulty {}: expected {}, found {}".format(difficulty, expected, actual)
            )

    if groups["steep_angle"]:
        verified_over_45 = sum(
            1
            for record in records
            if isinstance(record, dict)
            and record.get("evaluation_group") == "steep_angle"
            and record.get("angle_bin") == "over_45"
        )
        if verified_over_45 < groups["steep_angle"]:
            report.warnings.append(
                "steep_angle is an evaluation stratum: only {}/{} records are visually estimated over 45 degrees".format(
                    verified_over_45, groups["steep_angle"]
                )
            )

    return report


def validate_metadata(metadata_path: Path, project_root: Path) -> ValidationReport:
    """Load and validate a dataset metadata JSON file."""

    try:
        payload = load_metadata(metadata_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        report = ValidationReport(metadata_path=metadata_path)
        report.errors.append("unable to load metadata: {}".format(exc))
        return report
    return validate_payload(payload, project_root, metadata_path)

