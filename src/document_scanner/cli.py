"""Command-line entry point for setup inspection and future scanner commands."""

import argparse
import importlib.util
import platform
import sys
from pathlib import Path
from typing import Optional, Sequence

from . import __version__
from .dataset import validate_metadata


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATASET_DIR = PROJECT_ROOT / "cv19_test_images"
DEFAULT_METADATA_PATH = PROJECT_ROOT / "data" / "metadata" / "dataset.json"
DEFAULT_EDA_OUTPUT = PROJECT_ROOT / "outputs" / "eda"
DEFAULT_PREPROCESS_OUTPUT = PROJECT_ROOT / "outputs" / "preprocessing"
DEFAULT_SCAN_OUTPUT = PROJECT_ROOT / "outputs" / "scans"
DEFAULT_GUI_OUTPUT = PROJECT_ROOT / "outputs" / "saved_scans"
DEFAULT_EVALUATION_OUTPUT = PROJECT_ROOT / "outputs" / "evaluation"
DEFAULT_LABELS_PATH = PROJECT_ROOT / "data" / "metadata" / "evaluation_labels.json"
DEFAULT_EXPERIMENT_PATH = PROJECT_ROOT / "data" / "metadata" / "tuning_experiments.json"
DEFAULT_EXPERIMENT_OUTPUT = PROJECT_ROOT / "outputs" / "parameter_experiments"
DEFAULT_BENCHMARK_OUTPUT = PROJECT_ROOT / "outputs" / "benchmarks" / "convolution_benchmark.json"
DEFAULT_WEBCAM_OUTPUT = PROJECT_ROOT / "outputs" / "webcam_scans"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="document-scanner",
        description="OpenCV document scanner with headless and interactive modes",
    )
    parser.add_argument("--version", action="version", version=__version__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument(
        "--check-setup",
        action="store_true",
        help="check Python, required dependencies, and the 20-image dataset",
    )
    actions.add_argument(
        "--validate-dataset",
        action="store_true",
        help="validate metadata, files, counts, dimensions, and duplicates",
    )
    actions.add_argument(
        "--run-eda",
        action="store_true",
        help="analyze all metadata images and write tables and plots",
    )
    actions.add_argument(
        "--preprocess-image",
        type=Path,
        metavar="PATH",
        help="run grayscale, Gaussian blur, and Canny and save all stages",
    )
    actions.add_argument(
        "--scan-image",
        type=Path,
        metavar="PATH",
        help="detect, rectify, enhance, and save a document plus all stages",
    )
    actions.add_argument(
        "--gui-image",
        type=Path,
        metavar="PATH",
        help="open the interactive desktop scanner for one image",
    )
    actions.add_argument(
        "--evaluate-dataset",
        action="store_true",
        help="run all 20 images and merge human review labels",
    )
    actions.add_argument(
        "--run-parameter-experiments",
        action="store_true",
        help="compare declared default/tuned parameter cases",
    )
    actions.add_argument(
        "--benchmark-convolution",
        type=Path,
        metavar="IMAGE",
        help="compare NumPy loop/vectorized Gaussian blur with OpenCV",
    )
    actions.add_argument(
        "--export-pdf",
        type=Path,
        metavar="OUTPUT.pdf",
        help="export --pdf-images to a single or multipage PDF",
    )
    actions.add_argument(
        "--webcam",
        action="store_true",
        help="open real-time camera preview; S saves and Q/ESC exits",
    )
    parser.add_argument(
        "--metadata",
        type=Path,
        default=DEFAULT_METADATA_PATH,
        help="metadata JSON used with --validate-dataset",
    )
    parser.add_argument(
        "--eda-output",
        type=Path,
        default=DEFAULT_EDA_OUTPUT,
        help="output directory used with --run-eda",
    )
    parser.add_argument(
        "--preprocess-output",
        type=Path,
        default=DEFAULT_PREPROCESS_OUTPUT,
        help="base output directory used with --preprocess-image",
    )
    parser.add_argument("--blur-kernel", type=int, default=5, help="positive odd Gaussian kernel size")
    parser.add_argument("--canny-low", type=int, default=50, help="Canny low threshold (0-254)")
    parser.add_argument("--canny-high", type=int, default=150, help="Canny high threshold (1-255)")
    parser.add_argument(
        "--scan-output",
        type=Path,
        default=DEFAULT_SCAN_OUTPUT,
        help="base output directory used with --scan-image",
    )
    parser.add_argument(
        "--min-area-ratio",
        type=float,
        default=0.10,
        help="minimum contour area divided by image area",
    )
    parser.add_argument(
        "--epsilon-ratio",
        type=float,
        default=0.03,
        help="approxPolyDP epsilon divided by contour perimeter",
    )
    parser.add_argument(
        "--adaptive-block-size",
        type=int,
        default=21,
        help="odd local threshold block size",
    )
    parser.add_argument(
        "--adaptive-c",
        type=float,
        default=10.0,
        help="constant subtracted from the adaptive local threshold",
    )
    parser.add_argument(
        "--gui-output",
        type=Path,
        default=DEFAULT_GUI_OUTPUT,
        help="collision-free final scan directory used with --gui-image",
    )
    parser.add_argument(
        "--evaluation-output",
        type=Path,
        default=DEFAULT_EVALUATION_OUTPUT,
        help="batch evaluation output directory",
    )
    parser.add_argument(
        "--evaluation-labels",
        type=Path,
        default=DEFAULT_LABELS_PATH,
        help="human review label JSON; absent means unreviewed",
    )
    parser.add_argument(
        "--experiment-spec",
        type=Path,
        default=DEFAULT_EXPERIMENT_PATH,
        help="parameter experiment specification JSON",
    )
    parser.add_argument(
        "--experiment-output",
        type=Path,
        default=DEFAULT_EXPERIMENT_OUTPUT,
        help="parameter experiment output directory",
    )
    parser.add_argument(
        "--benchmark-output",
        type=Path,
        default=DEFAULT_BENCHMARK_OUTPUT,
        help="JSON output used with --benchmark-convolution",
    )
    parser.add_argument(
        "--benchmark-repeats",
        type=int,
        default=3,
        help="timed repetitions for each convolution implementation",
    )
    parser.add_argument(
        "--benchmark-max-dimension",
        type=int,
        default=256,
        help="largest benchmark image dimension (loop implementation is intentionally slow)",
    )
    parser.add_argument(
        "--pdf-images",
        type=Path,
        nargs="+",
        help="processed PNG/JPG paths used with --export-pdf",
    )
    parser.add_argument(
        "--pdf-orientation",
        choices=("auto", "portrait", "landscape"),
        default="auto",
        help="PDF page orientation; auto follows each image",
    )
    parser.add_argument("--pdf-margin-mm", type=float, default=10.0, help="PDF page margin")
    parser.add_argument("--pdf-dpi", type=int, default=150, help="PDF raster page resolution")
    parser.add_argument("--camera-index", type=int, default=0, help="camera device index")
    parser.add_argument(
        "--webcam-output",
        type=Path,
        default=DEFAULT_WEBCAM_OUTPUT,
        help="collision-free scan directory used by webcam mode",
    )
    return parser


def check_setup(dataset_dir: Path = DEFAULT_DATASET_DIR) -> bool:
    """Print setup status and return whether all Phase 00 prerequisites exist."""

    python_ok = sys.version_info >= (3, 8)
    numpy_ok = importlib.util.find_spec("numpy") is not None
    opencv_ok = importlib.util.find_spec("cv2") is not None
    image_count = 0
    if dataset_dir.is_dir():
        extensions = {".jpg", ".jpeg", ".png"}
        image_count = sum(
            1
            for path in dataset_dir.iterdir()
            if path.is_file() and path.suffix.lower() in extensions
        )
    dataset_ok = image_count == 20

    print("Document scanner setup")
    print("- Python {}: {}".format(platform.python_version(), "OK" if python_ok else "FAIL"))
    print("- NumPy: {}".format("OK" if numpy_ok else "MISSING"))
    print("- OpenCV: {}".format("OK" if opencv_ok else "MISSING"))
    print("- Dataset: {} images at {} ({})".format(
        image_count, dataset_dir, "OK" if dataset_ok else "EXPECTED 20"
    ))
    return python_ok and numpy_ok and opencv_ok and dataset_ok


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.check_setup:
        return 0 if check_setup() else 1
    if args.validate_dataset:
        report = validate_metadata(args.metadata, PROJECT_ROOT)
        print(report.format_text())
        return 0 if report.is_valid else 1
    if args.run_eda:
        from .eda import run_eda

        try:
            summary = run_eda(args.metadata, PROJECT_ROOT, args.eda_output)
        except (OSError, ValueError) as exc:
            print("EDA failed: {}".format(exc), file=sys.stderr)
            return 1
        print("EDA complete: {} images -> {}".format(summary["image_count"], args.eda_output))
        return 0
    if args.preprocess_image:
        from .config import ScannerConfig
        from .preprocessing import preprocess_path, save_debug_stages

        config = ScannerConfig(
            blur_kernel=args.blur_kernel,
            canny_low=args.canny_low,
            canny_high=args.canny_high,
        )
        run_dir = args.preprocess_output / args.preprocess_image.stem
        try:
            result = preprocess_path(args.preprocess_image, config)
            paths = save_debug_stages(result, run_dir)
        except (OSError, ValueError) as exc:
            print("Preprocessing failed: {}".format(exc), file=sys.stderr)
            return 1
        print("Preprocessing complete")
        print("- Parameters: blur={}, canny=({}, {})".format(
            config.blur_kernel, config.canny_low, config.canny_high
        ))
        for stage_name, path in paths.items():
            print("- {}: {}".format(stage_name, path))
        return 0
    if args.scan_image:
        from .config import ScannerConfig
        from .models import ScanStatus
        from .pipeline import save_scan_result, scan_path

        config = ScannerConfig(
            blur_kernel=args.blur_kernel,
            canny_low=args.canny_low,
            canny_high=args.canny_high,
            min_contour_area_ratio=args.min_area_ratio,
            polygon_epsilon_ratio=args.epsilon_ratio,
            adaptive_block_size=args.adaptive_block_size,
            adaptive_c=args.adaptive_c,
        )
        run_dir = args.scan_output / args.scan_image.stem
        result = scan_path(args.scan_image, config)
        try:
            paths = save_scan_result(result, run_dir)
        except (OSError, ValueError) as exc:
            print("Unable to save scan stages: {}".format(exc), file=sys.stderr)
            return 1
        print("Scan status: {}".format(result.status.value))
        print("- Message: {}".format(result.message))
        for stage_name, path in paths.items():
            print("- {}: {}".format(stage_name, path))
        return 0 if result.status == ScanStatus.SUCCESS else 2
    if args.gui_image:
        from .config import ScannerConfig
        from .gui import GuiUnavailableError, run_interactive_scanner

        config = ScannerConfig(
            blur_kernel=args.blur_kernel,
            canny_low=args.canny_low,
            canny_high=args.canny_high,
            min_contour_area_ratio=args.min_area_ratio,
            polygon_epsilon_ratio=args.epsilon_ratio,
            adaptive_block_size=args.adaptive_block_size,
            adaptive_c=args.adaptive_c,
        )
        try:
            summary = run_interactive_scanner(args.gui_image, config, args.gui_output)
        except (GuiUnavailableError, OSError, ValueError) as exc:
            print("Interactive scanner failed: {}".format(exc), file=sys.stderr)
            return 1
        print("Interactive scanner closed")
        print("- Recalculations: {}".format(summary.recalculation_count))
        print("- Last status: {}".format(summary.last_status.value))
        if summary.saved_path is not None:
            print("- Last saved scan: {}".format(summary.saved_path))
        return 0
    if args.evaluate_dataset:
        from .config import ScannerConfig
        from .evaluation import run_batch_evaluation

        config = ScannerConfig(
            blur_kernel=args.blur_kernel,
            canny_low=args.canny_low,
            canny_high=args.canny_high,
            min_contour_area_ratio=args.min_area_ratio,
            polygon_epsilon_ratio=args.epsilon_ratio,
            adaptive_block_size=args.adaptive_block_size,
            adaptive_c=args.adaptive_c,
        )
        try:
            payload = run_batch_evaluation(
                args.metadata,
                args.evaluation_labels if args.evaluation_labels.is_file() else None,
                PROJECT_ROOT,
                args.evaluation_output,
                config,
            )
        except (OSError, ValueError) as exc:
            print("Evaluation failed: {}".format(exc), file=sys.stderr)
            return 1
        print("Evaluation complete: {} records -> {}".format(len(payload["records"]), args.evaluation_output))
        for summary in payload["summaries"]:
            print("- {}/{}: reviewed={}, success={}, partial={}, failure={}, rate={}".format(
                summary["dimension"], summary["group"], summary["reviewed_count"],
                summary["success"], summary["partial"], summary["failure"],
                summary["success_rate_percent"],
            ))
        return 0
    if args.run_parameter_experiments:
        from .evaluation import run_parameter_experiments

        try:
            payload = run_parameter_experiments(
                args.metadata,
                args.experiment_spec,
                PROJECT_ROOT,
                args.experiment_output,
            )
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print("Parameter experiments failed: {}".format(exc), file=sys.stderr)
            return 1
        print("Parameter experiments complete: {} cases -> {}".format(
            len(payload["cases"]), args.experiment_output
        ))
        return 0
    if args.benchmark_convolution:
        from .convolution import benchmark_gaussian_methods, save_benchmark
        from .image_io import load_image

        try:
            payload = benchmark_gaussian_methods(
                load_image(args.benchmark_convolution),
                kernel_size=args.blur_kernel,
                repeats=args.benchmark_repeats,
                max_dimension=args.benchmark_max_dimension,
            )
            output_path = save_benchmark(payload, args.benchmark_output)
        except (OSError, ValueError) as exc:
            print("Convolution benchmark failed: {}".format(exc), file=sys.stderr)
            return 1
        print("Convolution benchmark complete -> {}".format(output_path))
        for name, elapsed in payload["median_ms"].items():
            print("- {}: {:.3f} ms".format(name, elapsed))
        print("- OpenCV max absolute error: {}".format(
            payload["agreement"]["opencv_max_absolute_error"]
        ))
        return 0
    if args.export_pdf:
        from .pdf_export import export_images_to_pdf

        if not args.pdf_images:
            print("PDF export failed: --pdf-images requires at least one path", file=sys.stderr)
            return 1
        try:
            output_path = export_images_to_pdf(
                args.pdf_images,
                args.export_pdf,
                orientation=args.pdf_orientation,
                margin_mm=args.pdf_margin_mm,
                dpi=args.pdf_dpi,
            )
        except (OSError, RuntimeError, ValueError) as exc:
            print("PDF export failed: {}".format(exc), file=sys.stderr)
            return 1
        print("PDF export complete: {} page(s) -> {}".format(
            len(args.pdf_images), output_path
        ))
        return 0
    if args.webcam:
        from .config import ScannerConfig
        from .webcam import WebcamUnavailableError, run_webcam_scanner

        config = ScannerConfig(
            blur_kernel=args.blur_kernel,
            canny_low=args.canny_low,
            canny_high=args.canny_high,
            min_contour_area_ratio=args.min_area_ratio,
            polygon_epsilon_ratio=args.epsilon_ratio,
            adaptive_block_size=args.adaptive_block_size,
            adaptive_c=args.adaptive_c,
        )
        try:
            summary = run_webcam_scanner(
                args.camera_index,
                config,
                args.webcam_output,
            )
        except (OSError, ValueError, WebcamUnavailableError) as exc:
            print("Webcam scanner failed: {}".format(exc), file=sys.stderr)
            return 1
        print("Webcam scanner closed")
        print("- Frames: {}".format(summary.frames_processed))
        print("- Captures: {}".format(summary.captures_saved))
        return 0
    parser.print_help()
    return 0

