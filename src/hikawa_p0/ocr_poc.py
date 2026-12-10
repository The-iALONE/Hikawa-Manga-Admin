import json
import platform
import time
import unicodedata
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any, Sequence

from PIL import Image, ImageDraw, ImageFilter, ImageFont


FONT_PATHS = {
    "tahoma": Path(r"C:\Windows\Fonts\tahoma.ttf"),
    "yugothic": Path(r"C:\Windows\Fonts\YuGothR.ttc"),
}
OCR_VARIANTS = ("clean", "small", "low_contrast", "rotated", "blurred")


def levenshtein_distance(reference: Sequence[str], prediction: Sequence[str]) -> int:
    previous = list(range(len(prediction) + 1))
    for row_index, reference_item in enumerate(reference, start=1):
        current = [row_index]
        for column_index, prediction_item in enumerate(prediction, start=1):
            current.append(min(
                current[-1] + 1,
                previous[column_index] + 1,
                previous[column_index - 1] + (reference_item != prediction_item),
            ))
        previous = current
    return previous[-1]


def normalize_for_cer(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return "".join(character for character in normalized if not character.isspace())


def order_horizontal_detections(detections: list[Any]) -> list[Any]:
    return sorted(
        detections,
        key=lambda detection: min(point[0] for point in detection[0]),
    )


def _score(record: dict[str, str], prediction: str) -> dict[str, Any]:
    reference = normalize_for_cer(record["text"])
    normalized_prediction = normalize_for_cer(prediction)
    cer = (
        levenshtein_distance(reference, normalized_prediction) / len(reference)
        if reference
        else 0.0
    )
    wer = None
    if record["language"] == "en":
        reference_words = unicodedata.normalize("NFKC", record["text"]).casefold().split()
        prediction_words = unicodedata.normalize("NFKC", prediction).casefold().split()
        wer = (
            levenshtein_distance(reference_words, prediction_words) / len(reference_words)
            if reference_words
            else 0.0
        )
    return {
        "reference": record["text"],
        "prediction": prediction,
        "exact_match": reference == normalized_prediction,
        "cer": round(cer, 4),
        "wer": round(wer, 4) if wer is not None else None,
    }


def _render_region(record: dict[str, str], variant: str, output: Path) -> None:
    font_path = FONT_PATHS[record["font"]]
    if not font_path.is_file():
        raise FileNotFoundError(f"required font not found: {font_path}")

    image = Image.new("RGB", (1000, 180), "#eeeeee")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        (18, 14, 982, 166),
        radius=48,
        fill="white",
        outline="#444444",
        width=3,
    )
    font_size = 30 if variant == "small" else 42
    font = ImageFont.truetype(str(font_path), font_size)
    bounds = draw.textbbox((0, 0), record["text"], font=font)
    while bounds[2] - bounds[0] > 900 and font_size > 22:
        font_size -= 2
        font = ImageFont.truetype(str(font_path), font_size)
        bounds = draw.textbbox((0, 0), record["text"], font=font)

    text_width = bounds[2] - bounds[0]
    text_height = bounds[3] - bounds[1]
    x = (image.width - text_width) // 2 - bounds[0]
    y = (image.height - text_height) // 2 - bounds[1]
    text_color = "#777777" if variant == "low_contrast" else "#111111"
    draw.text((x, y), record["text"], fill=text_color, font=font)
    if variant == "rotated":
        image = image.rotate(
            4,
            resample=Image.Resampling.BICUBIC,
            expand=False,
            fillcolor="#eeeeee",
        )
    elif variant == "blurred":
        image = image.filter(ImageFilter.GaussianBlur(radius=0.7))

    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, format="PNG")


def _load_records(dataset: Path, limit_per_language: int) -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    counts = {"en": 0, "ja": 0}
    for line_number, line in enumerate(dataset.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        record = json.loads(line)
        required = {"id", "language", "text", "font"}
        if not required.issubset(record):
            raise ValueError(f"{dataset}:{line_number}: missing OCR record fields")
        language = record["language"]
        if language not in counts:
            raise ValueError(f"{dataset}:{line_number}: unsupported language {language!r}")
        if counts[language] < limit_per_language:
            records.append(record)
            counts[language] += 1
    if not records:
        raise ValueError(f"no OCR records selected from {dataset}")
    return records


def run_ocr_poc(
    dataset: Path,
    image_directory: Path,
    limit_per_language: int,
) -> dict[str, Any]:
    if limit_per_language < 1:
        raise ValueError("limit_per_language must be greater than zero")
    base_records = _load_records(dataset, limit_per_language)
    records = [
        {**record, "variant": variant, "id": f"{record['id']}-{variant}"}
        for record in base_records
        for variant in OCR_VARIANTS
    ]
    image_paths: dict[str, Path] = {}
    for record in records:
        image_path = image_directory / f"{record['id']}.png"
        _render_region(record, record["variant"], image_path)
        image_paths[record["id"]] = image_path

    import easyocr
    import torch
    from manga_ocr import MangaOcr

    readers: dict[str, Any] = {}
    initialization_seconds: dict[str, float] = {}
    for language in sorted({record["language"] for record in records}):
        started = time.perf_counter()
        readers[language] = easyocr.Reader([language], gpu=False, verbose=False)
        initialization_seconds[f"easyocr_{language}"] = round(
            time.perf_counter() - started, 3
        )

    manga_reader = None
    if any(record["language"] == "ja" for record in records):
        started = time.perf_counter()
        manga_reader = MangaOcr()
        initialization_seconds["manga_ocr_ja"] = round(
            time.perf_counter() - started, 3
        )

    results: list[dict[str, Any]] = []
    for record in records:
        easy_reader = readers[record["language"]]
        started = time.perf_counter()
        detections = easy_reader.readtext(
            str(image_paths[record["id"]]),
            detail=1,
            paragraph=False,
        )
        detections = order_horizontal_detections(detections)
        easy_prediction = " ".join(detection[1] for detection in detections)
        results.append({
            "record_id": record["id"],
            "language": record["language"],
            "engine": f"easyocr_{record['language']}",
            "elapsed_seconds": round(time.perf_counter() - started, 3),
            "confidence": (
                round(sum(detection[2] for detection in detections) / len(detections), 4)
                if detections
                else None
            ),
            "variant": record["variant"],
            **_score(record, easy_prediction),
        })

        if record["language"] == "ja" and manga_reader is not None:
            started = time.perf_counter()
            manga_prediction = manga_reader(str(image_paths[record["id"]]))
            results.append({
                "record_id": record["id"],
                "language": "ja",
                "engine": "manga_ocr_ja",
                "elapsed_seconds": round(time.perf_counter() - started, 3),
                "confidence": None,
                "variant": record["variant"],
                **_score(record, manga_prediction),
            })

    engine_summaries: dict[str, dict[str, Any]] = {}
    for engine in sorted({result["engine"] for result in results}):
        engine_results = [result for result in results if result["engine"] == engine]
        variant_summaries = {}
        for variant in OCR_VARIANTS:
            variant_results = [
                result for result in engine_results if result["variant"] == variant
            ]
            if variant_results:
                variant_summaries[variant] = {
                    "sample_count": len(variant_results),
                    "exact_match_count": sum(
                        result["exact_match"] for result in variant_results
                    ),
                    "mean_cer": round(
                        sum(result["cer"] for result in variant_results)
                        / len(variant_results),
                        4,
                    ),
                }
        engine_summaries[engine] = {
            "sample_count": len(engine_results),
            "exact_match_count": sum(result["exact_match"] for result in engine_results),
            "mean_cer": round(
                sum(result["cer"] for result in engine_results) / len(engine_results), 4
            ),
            "mean_inference_seconds": round(
                sum(result["elapsed_seconds"] for result in engine_results)
                / len(engine_results),
                3,
            ),
            "initialization_seconds": initialization_seconds[engine],
            "variants": variant_summaries,
        }

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "torch": torch.__version__,
            "cuda_available": torch.cuda.is_available(),
        },
        "dataset": str(dataset),
        "image_directory": str(image_directory),
        "base_record_count": len(base_records),
        "sample_count": len(records),
        "scope": (
            "synthetic, horizontal single-line speech-bubble crops with clean, "
            "small-font, low-contrast, rotated, and blurred variants"
        ),
        "engines": engine_summaries,
        "results": results,
    }
