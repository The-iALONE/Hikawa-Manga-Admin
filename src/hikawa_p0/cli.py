import argparse
import json
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from .benchmark import run_benchmark, write_report
from .bubble_fit import (
    BubbleFitError,
    load_bubble_boxes,
    load_persian_texts,
    run_bubble_fit,
)
from .cleaning_benchmark import (
    ALL_METHODS,
    CleaningBenchmarkError,
    default_lama_script,
    load_cleaning_pages,
    run_cleaning_benchmark,
    write_cleaning_report,
)
from .cost import CostEstimate
from .dataset import load_dialogues
from .image_poc import run_image_poc
from .ocr_compare import (
    OcrEngineUnavailableError,
    run_ocr_comparison,
    write_ocr_comparison_report,
)
from .ocr_poc import run_ocr_poc
from .provider import OpenAICompatibleProvider
from .region_annotations import (
    RegionAnnotationError,
    render_region_annotation_previews,
)
from .region_benchmark import run_region_benchmark, write_region_benchmark_report
from .schema import validate_candidate
from .webhooks import (
    WebhookError,
    send_benchmark_completed,
    send_ocr_comparison_completed,
)


ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "benchmarks" / "data" / "dialogues.jsonl"


def nvidia_gpu_summary() -> dict[str, str]:
    nvidia_smi = shutil.which("nvidia-smi")
    if not nvidia_smi:
        return {"available": "false"}
    result = subprocess.run(
        [
            nvidia_smi,
            "--query-gpu=name,memory.total,driver_version",
            "--format=csv,noheader",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return {"available": "unknown", "error": result.stderr.strip()}
    return {"available": "true", "summary": result.stdout.strip()}


def command_validate(args: argparse.Namespace) -> int:
    records = load_dialogues(args.dataset)
    print(json.dumps({
        "valid": True,
        "record_count": len(records),
        "dataset": str(args.dataset),
        "categories": sorted({record["category"] for record in records}),
    }, ensure_ascii=False, indent=2))
    return 0


def command_cost(args: argparse.Namespace) -> int:
    one_call = CostEstimate("one_structured_call", 650, 900, args.input, args.output)
    three_calls = CostEstimate("three_separate_calls", 1350, 900, args.input, args.output)
    table = {}
    for estimate in (one_call, three_calls):
        table[estimate.approach] = {
            str(count): round(estimate.cost(count), 6)
            for count in (100, 1_000, 10_000)
        }
    print(json.dumps(table, indent=2))
    return 0


def command_smoke(args: argparse.Namespace) -> int:
    records = load_dialogues(args.dataset)
    provider = OpenAICompatibleProvider(
        base_url=args.base_url,
        model=args.model,
        api_key_env=args.api_key_env,
        timeout_seconds=args.timeout,
        max_tokens=args.max_tokens,
    )
    candidate_type = args.candidate_type
    record = records[0]
    messages = [
        {
            "role": "system",
            "content": (
                "Return exactly one valid JSON object for a Persian manga dialogue "
                "translation. Preserve traceability and do not return markdown. "
                "semantic_notes, cultural_notes, character_voice_notes, and "
                "uncertainties must each be arrays of strings, even if empty; "
                "never return a string for these fields."
            ),
        },
        {
            "role": "user",
            "content": json.dumps(
                {
                    "candidate_type": candidate_type,
                    "source_english": record["source_english"],
                    "character": record["character"],
                    "required_json": {
                        "candidate_type": candidate_type,
                        "source_english": "string",
                        "persian": "string",
                        "semantic_notes": ["string"],
                        "cultural_notes": ["string"],
                        "character_voice_notes": ["string"],
                        "uncertainties": ["string"],
                    },
                },
                ensure_ascii=False,
            ),
        },
    ]
    result = provider.complete_json(messages)
    valid, errors = validate_candidate(result.payload)
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "gpu": nvidia_gpu_summary(),
        "provider": {"base_url": args.base_url, "model": args.model},
        "dataset_record": record["id"],
        "elapsed_seconds": round(result.elapsed_seconds, 3),
        "usage": result.usage,
        "schema_valid": valid,
        "schema_errors": errors,
        "payload": result.payload,
    }
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if valid else 2


def send_webhook(sender, app_id: str, report: dict) -> dict:
    try:
        return {"sent": True, **sender(app_id, report)}
    except WebhookError as exc:
        print(f"Webhook not sent: {exc}", file=sys.stderr)
        return {"sent": False, "error": f"{type(exc).__name__}: {exc}"}


def command_benchmark(args: argparse.Namespace) -> int:
    provider = OpenAICompatibleProvider(
        base_url=args.base_url,
        model=args.model,
        api_key_env=args.api_key_env,
        timeout_seconds=args.timeout,
        max_tokens=args.max_tokens,
    )
    report = run_benchmark(
        provider=provider,
        dataset=args.dataset,
        limit=args.limit,
        strategy=args.strategy,
    )
    report["environment"]["gpu"] = nvidia_gpu_summary()
    write_report(report, args.output)
    summary = {
        "report": str(args.output),
        "record_count": report["record_count"],
        "strategies": {
            name: {key: value for key, value in summary.items() if key != "entries"}
            for name, summary in report["strategies"].items()
        },
    }
    if args.webhook_app:
        summary["webhook"] = send_webhook(
            send_benchmark_completed, args.webhook_app, report
        )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def command_environment(args: argparse.Namespace) -> int:
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "gpu": nvidia_gpu_summary(),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def command_image_poc(args: argparse.Namespace) -> int:
    report = run_image_poc(args.output, args.font)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["raqm_available"] and report["pixel_preservation"]["passed"] else 2


def command_bubble_fit(args: argparse.Namespace) -> int:
    try:
        texts = load_persian_texts(args.dataset, limit=args.limit)
        boxes = load_bubble_boxes(args.annotations)
        report = run_bubble_fit(
            texts,
            boxes,
            args.font,
            max_font_size=args.max_font_size,
            min_font_size=args.min_font_size,
            padding_px=args.padding,
            readable_font_size=args.readable_font_size,
        )
    except BubbleFitError as exc:
        print(f"Bubble fit failed: {exc}", file=sys.stderr)
        return 2
    write_report(report, args.output)
    print(json.dumps({
        "report": str(args.output),
        "raqm_available": report["raqm_available"],
        "case_count": report.get("case_count"),
        "summary": report["summary"],
    }, ensure_ascii=False, indent=2))
    return 0 if report["raqm_available"] else 2


def command_ocr_poc(args: argparse.Namespace) -> int:
    print(
        "Running synthetic OCR samples on CPU; first use may download model weights.",
        flush=True,
    )
    report = run_ocr_poc(
        dataset=args.dataset,
        image_directory=args.image_directory,
        limit_per_language=args.limit_per_language,
    )
    write_report(report, args.output)
    print(json.dumps({
        "report": str(args.output),
        "sample_count": report["sample_count"],
        "engines": report["engines"],
    }, ensure_ascii=False, indent=2))
    return 0


def command_ocr_compare(args: argparse.Namespace) -> int:
    print(
        "Running selected OCR engines on synthetic English/Japanese samples; "
        "first use may download model weights.",
        flush=True,
    )
    try:
        report = run_ocr_comparison(
            dataset=args.dataset,
            image_directory=args.image_directory,
            limit_per_language=args.limit_per_language,
            engine_names=args.engines,
        )
    except OcrEngineUnavailableError as exc:
        print(f"OCR engine unavailable: {exc}", file=sys.stderr)
        return 2
    write_ocr_comparison_report(report, args.output)
    summary = {
        "report": str(args.output),
        "sample_count": report["sample_count"],
        "engines": report["engines"],
    }
    if args.webhook_app:
        summary["webhook"] = send_webhook(
            send_ocr_comparison_completed, args.webhook_app, report
        )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def command_region_benchmark(args: argparse.Namespace) -> int:
    print(
        "Rendering synthetic multi-region pages and evaluating the segmentation baseline.",
        flush=True,
    )
    report = run_region_benchmark(
        dataset=args.dataset,
        image_directory=args.image_directory,
        limit_per_language=args.limit_per_language,
        iou_threshold=args.iou_threshold,
        include_easyocr=args.easyocr,
    )
    write_region_benchmark_report(report, args.output)
    print(json.dumps({
        "report": str(args.output),
        "record_count": report["record_count"],
        "page_count": report["page_count"],
        "summary": report["summary"],
    }, ensure_ascii=False, indent=2))
    return 0


def default_lama_python() -> Path | None:
    for relative in (".venv-lama/Scripts/python.exe", ".venv-lama/bin/python"):
        candidate = ROOT / relative
        if candidate.is_file():
            return candidate
    return None


def command_cleaning_benchmark(args: argparse.Namespace) -> int:
    print(
        "Running inpainting on the annotated text regions; LaMa runs in "
        "its own interpreter and may be slow on CPU.",
        flush=True,
    )
    try:
        pages = load_cleaning_pages(
            args.annotations,
            args.image_root,
            input_languages=args.input_language,
        )
        report = run_cleaning_benchmark(
            pages,
            args.methods,
            args.preview_directory,
            args.lama_python or default_lama_python(),
            args.lama_script,
            margin=args.margin,
            radius=args.radius,
            input_languages=args.input_language,
        )
    except CleaningBenchmarkError as exc:
        print(f"Cleaning benchmark failed: {exc}", file=sys.stderr)
        return 2
    write_cleaning_report(report, args.output)
    print(json.dumps({
        "report": str(args.output),
        "page_count": len(pages),
        "input_languages": report["input_languages"],
        "skipped_region_count": len(report["skipped_regions"]),
        "summary": {
            name: method["summary"] for name, method in report["methods"].items()
        },
        "unavailable": report["unavailable"],
    }, ensure_ascii=False, indent=2))
    return 0


def command_webhook_test(args: argparse.Namespace) -> int:
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dataset": "webhook-smoke-test",
        "record_count": 0,
        "strategies": {},
    }
    try:
        delivery = send_benchmark_completed(args.app, report)
    except WebhookError as exc:
        print(f"Webhook not sent: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"webhook": delivery}, ensure_ascii=False, indent=2))
    return 0


def command_review_region_annotations(args: argparse.Namespace) -> int:
    try:
        report = render_region_annotation_previews(
            args.annotations,
            args.image_root,
            args.output_directory,
        )
    except RegionAnnotationError as exc:
        print(f"Invalid region annotations: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hikawa-p0")
    sub = parser.add_subparsers(dest="command", required=True)

    validate = sub.add_parser("validate-dataset")
    validate.add_argument("--dataset", type=Path, default=DATASET)
    validate.set_defaults(handler=command_validate)

    cost = sub.add_parser("cost")
    cost.add_argument("--input", type=float, default=2.0)
    cost.add_argument("--output", type=float, default=10.0)
    cost.set_defaults(handler=command_cost)

    environment = sub.add_parser("environment")
    environment.set_defaults(handler=command_environment)

    image_poc = sub.add_parser("image-poc")
    image_poc.add_argument(
        "--output",
        type=Path,
        default=ROOT / "reports" / "persian-render-poc.png",
    )
    image_poc.add_argument(
        "--font",
        type=Path,
        default=Path(r"C:\Windows\Fonts\tahoma.ttf"),
    )
    image_poc.set_defaults(handler=command_image_poc)

    bubble_fit = sub.add_parser("bubble-fit")
    bubble_fit.add_argument(
        "--annotations",
        type=Path,
        default=ROOT / "reports" / "manga-test-dep-region-annotations.json",
    )
    bubble_fit.add_argument("--dataset", type=Path, default=DATASET)
    bubble_fit.add_argument(
        "--font",
        type=Path,
        default=Path(r"C:\Windows\Fonts\tahoma.ttf"),
    )
    bubble_fit.add_argument("--max-font-size", type=int, default=64)
    bubble_fit.add_argument("--readable-font-size", type=int, default=18)
    bubble_fit.add_argument("--min-font-size", type=int, default=8)
    bubble_fit.add_argument("--padding", type=int, default=6)
    bubble_fit.add_argument(
        "--limit", type=int, default=None, help="maximum number of dataset texts"
    )
    bubble_fit.add_argument(
        "--output",
        type=Path,
        default=ROOT / "reports" / "bubble-fit.json",
    )
    bubble_fit.set_defaults(handler=command_bubble_fit)

    ocr_poc = sub.add_parser("ocr-poc")
    ocr_poc.add_argument(
        "--dataset",
        type=Path,
        default=ROOT / "benchmarks" / "data" / "ocr_regions.jsonl",
    )
    ocr_poc.add_argument(
        "--image-directory",
        type=Path,
        default=ROOT / "reports" / "ocr-poc" / "images",
    )
    ocr_poc.add_argument(
        "--limit-per-language",
        type=int,
        default=1,
        help="number of base phrases per language; each is rendered in five variants",
    )
    ocr_poc.add_argument(
        "--output",
        type=Path,
        default=ROOT / "reports" / "ocr-poc.json",
    )
    ocr_poc.set_defaults(handler=command_ocr_poc)

    ocr_compare = sub.add_parser("ocr-compare")
    ocr_compare.add_argument(
        "--dataset",
        type=Path,
        default=ROOT / "benchmarks" / "data" / "ocr_regions.jsonl",
    )
    ocr_compare.add_argument(
        "--image-directory",
        type=Path,
        default=ROOT / "reports" / "ocr-compare" / "images",
    )
    ocr_compare.add_argument(
        "--limit-per-language",
        type=int,
        default=40,
        help="maximum number of base phrases per language",
    )
    ocr_compare.add_argument(
        "--engines",
        nargs="+",
        choices=("easyocr", "paddleocr", "doctr", "manga-ocr"),
        default=["easyocr", "doctr", "manga-ocr"],
    )
    ocr_compare.add_argument(
        "--output",
        type=Path,
        default=ROOT / "reports" / "ocr-engine-comparison.json",
    )
    ocr_compare.add_argument(
        "--webhook-app",
        default="",
        help="Svix application id or uid that receives the completed event",
    )
    ocr_compare.set_defaults(handler=command_ocr_compare)

    region_benchmark = sub.add_parser("region-benchmark")
    region_benchmark.add_argument(
        "--dataset",
        type=Path,
        default=ROOT / "benchmarks" / "data" / "ocr_regions.jsonl",
    )
    region_benchmark.add_argument(
        "--image-directory",
        type=Path,
        default=ROOT / "reports" / "region-benchmark" / "images",
    )
    region_benchmark.add_argument(
        "--limit-per-language",
        type=int,
        default=40,
        help="maximum number of English and Japanese source texts to render",
    )
    region_benchmark.add_argument(
        "--iou-threshold",
        type=float,
        default=0.5,
        help="minimum box IoU for a detection to count as a match",
    )
    region_benchmark.add_argument(
        "--easyocr",
        action="store_true",
        help="also evaluate EasyOCR text-line detection (requires the ocr extra)",
    )
    region_benchmark.add_argument(
        "--output",
        type=Path,
        default=ROOT / "reports" / "region-benchmark.json",
    )
    region_benchmark.set_defaults(handler=command_region_benchmark)

    review_annotations = sub.add_parser("review-region-annotations")
    review_annotations.add_argument("--annotations", type=Path, required=True)
    review_annotations.add_argument("--image-root", type=Path, default=ROOT)
    review_annotations.add_argument(
        "--output-directory",
        type=Path,
        default=ROOT / "reports" / "region-annotation-previews",
    )
    review_annotations.set_defaults(handler=command_review_region_annotations)

    smoke = sub.add_parser("smoke")
    smoke.add_argument("--base-url", default="http://127.0.0.1:11434/v1")
    smoke.add_argument("--model", default="qwen3.6")
    smoke.add_argument("--api-key-env", default="")
    smoke.add_argument("--timeout", type=int, default=120)
    smoke.add_argument("--max-tokens", type=int, default=384)
    smoke.add_argument("--candidate-type", default="faithful")
    smoke.add_argument("--dataset", type=Path, default=DATASET)
    smoke.add_argument("--output", type=Path)
    smoke.set_defaults(handler=command_smoke)

    benchmark = sub.add_parser("benchmark")
    benchmark.add_argument("--base-url", default="http://127.0.0.1:8080/v1")
    benchmark.add_argument("--model", default="Qwen3.6-35B-A3B-UD-Q2_K_XL")
    benchmark.add_argument("--api-key-env", default="")
    benchmark.add_argument("--timeout", type=int, default=180)
    benchmark.add_argument("--max-tokens", type=int, default=1024)
    benchmark.add_argument("--dataset", type=Path, default=DATASET)
    benchmark.add_argument("--limit", type=int, default=5)
    benchmark.add_argument(
        "--strategy",
        choices=("both", "one_call", "three_calls"),
        default="both",
    )
    benchmark.add_argument(
        "--output",
        type=Path,
        default=ROOT / "reports" / "translation-benchmarks" / "qwen-local-benchmark.json",
    )
    benchmark.add_argument(
        "--webhook-app",
        default="",
        help="Svix application id or uid that receives the completed event",
    )
    benchmark.set_defaults(handler=command_benchmark)

    cleaning = sub.add_parser("cleaning-benchmark")
    cleaning.add_argument(
        "--annotations",
        type=Path,
        default=ROOT / "reports" / "manga-test-dep-region-annotations.json",
    )
    cleaning.add_argument("--image-root", type=Path, default=ROOT)
    cleaning.add_argument(
        "--methods", nargs="+", choices=ALL_METHODS, default=list(ALL_METHODS)
    )
    cleaning.add_argument(
        "--input-language",
        nargs="+",
        choices=("en", "ja"),
        default=["en"],
        help=(
            "source languages to clean; text in other languages, such as "
            "Japanese sound effects, stays on the artwork"
        ),
    )
    cleaning.add_argument("--margin", type=int, default=3)
    cleaning.add_argument("--radius", type=int, default=3)
    cleaning.add_argument(
        "--lama-python",
        type=Path,
        default=None,
        help="interpreter of the environment that has simple-lama-inpainting",
    )
    cleaning.add_argument("--lama-script", type=Path, default=default_lama_script())
    cleaning.add_argument(
        "--preview-directory",
        type=Path,
        default=ROOT / "reports" / "cleaning-benchmark",
    )
    cleaning.add_argument(
        "--output",
        type=Path,
        default=ROOT / "reports" / "cleaning-benchmark.json",
    )
    cleaning.set_defaults(handler=command_cleaning_benchmark)

    webhook_test = sub.add_parser("webhook-test")
    webhook_test.add_argument(
        "--app",
        required=True,
        help="Svix application id or uid that receives the sample event",
    )
    webhook_test.set_defaults(handler=command_webhook_test)

    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    raise SystemExit(args.handler(args))
