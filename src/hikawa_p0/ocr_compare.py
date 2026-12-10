import json
import platform
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any

from .benchmark import write_report
from .ocr_poc import (
    OCR_VARIANTS,
    _load_records,
    _render_region,
    _score,
    order_horizontal_detections,
)


SUPPORTED_ENGINES = ("easyocr", "paddleocr", "doctr", "manga-ocr")
ENGINE_DISTRIBUTIONS = {
    "easyocr": ("easyocr",),
    "paddleocr": ("paddleocr", "paddlepaddle"),
    "doctr": ("python-doctr",),
    "manga-ocr": ("manga-ocr",),
}


class OcrEngineUnavailableError(RuntimeError):
    pass


def _paddle_result_text(result: Any) -> tuple[str, float | None]:
    payload = result.json
    if callable(payload):
        payload = payload()
    if isinstance(payload, str):
        payload = json.loads(payload)
    if not isinstance(payload, dict):
        raise TypeError("PaddleOCR result JSON must be an object")

    recognition = payload.get("res", payload)
    if not isinstance(recognition, dict):
        raise TypeError("PaddleOCR result 'res' must be an object")
    texts = recognition.get("rec_texts")
    polygons = recognition.get("rec_polys", recognition.get("dt_polys"))
    scores = recognition.get("rec_scores")
    if not isinstance(texts, list) or not isinstance(polygons, list):
        raise ValueError("PaddleOCR result is missing recognized texts or polygons")
    if len(texts) != len(polygons):
        raise ValueError("PaddleOCR text and polygon counts do not match")
    if scores is not None and len(scores) != len(texts):
        raise ValueError("PaddleOCR text and score counts do not match")

    detections = [
        [polygon, text]
        for text, polygon in zip(texts, polygons)
    ]
    detections = order_horizontal_detections(detections)
    text = " ".join(item[1] for item in detections)
    confidence = (
        sum(float(score) for score in scores) / len(scores)
        if scores
        else None
    )
    return text, round(confidence, 4) if confidence is not None else None


def _doctr_page_text(page: Any) -> tuple[str, float | None]:
    lines: list[str] = []
    confidences: list[float] = []
    for block in page.blocks:
        for line in block.lines:
            words = [word.value for word in line.words]
            if words:
                lines.append(" ".join(words))
            confidences.extend(float(word.confidence) for word in line.words)
    confidence = sum(confidences) / len(confidences) if confidences else None
    return " ".join(lines), round(confidence, 4) if confidence is not None else None


def _engines_for_language(engine_names: list[str], language: str) -> list[str]:
    return [
        engine_name
        for engine_name in engine_names
        if engine_name.endswith(f"_{language}")
    ]


def _load_engines(names: list[str]) -> dict[str, Any]:
    engines: dict[str, Any] = {}
    languages = ("en", "ja")

    if "easyocr" in names:
        try:
            import easyocr
        except ImportError as exc:
            raise OcrEngineUnavailableError(
                f"EasyOCR could not be imported: {exc}"
            ) from exc

        for language in languages:
            engines[f"easyocr_{language}"] = easyocr.Reader(
                [language], gpu=False, verbose=False
            )

    if "paddleocr" in names:
        try:
            from paddleocr import PaddleOCR
        except ImportError as exc:
            raise OcrEngineUnavailableError(
                f"PaddleOCR could not be imported: {exc}"
            ) from exc

        for language, paddle_language in (("en", "en"), ("ja", "japan")):
            engines[f"paddleocr_{language}"] = PaddleOCR(
                lang=paddle_language,
                device="cpu",
                use_doc_orientation_classify=False,
                use_doc_unwarping=False,
                use_textline_orientation=False,
                engine="paddle",
            )

    if "doctr" in names:
        try:
            from doctr.models import ocr_predictor
        except ImportError as exc:
            raise OcrEngineUnavailableError(
                f"docTR could not be imported: {exc}"
            ) from exc

        engines["doctr_en"] = ocr_predictor(
            det_arch="fast_base",
            reco_arch="crnn_vgg16_bn",
            pretrained=True,
            assume_straight_pages=True,
        )

    if "manga-ocr" in names:
        try:
            from manga_ocr import MangaOcr
        except ImportError as exc:
            raise OcrEngineUnavailableError(
                f"Manga OCR could not be imported: {exc}"
            ) from exc

        engines["manga_ocr_ja"] = MangaOcr()

    return engines


def _recognize(engine_name: str, engine: Any, image_path: Path) -> tuple[str, float | None]:
    if engine_name.startswith("easyocr_"):
        detections = engine.readtext(
            str(image_path),
            detail=1,
            paragraph=False,
        )
        detections = order_horizontal_detections(detections)
        text = " ".join(detection[1] for detection in detections)
        confidence = (
            sum(float(detection[2]) for detection in detections) / len(detections)
            if detections
            else None
        )
        return text, round(confidence, 4) if confidence is not None else None

    if engine_name.startswith("paddleocr_"):
        results = engine.predict(str(image_path))
        if not results:
            return "", None
        return _paddle_result_text(results[0])

    if engine_name == "doctr_en":
        from doctr.io import DocumentFile

        result = engine(DocumentFile.from_images(str(image_path)))
        return _doctr_page_text(result.pages[0])

    if engine_name == "manga_ocr_ja":
        return engine(str(image_path)), None

    raise ValueError(f"unsupported OCR engine: {engine_name}")


def _summarize(results: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    summaries: dict[str, dict[str, Any]] = {}
    for engine_name in sorted({result["engine"] for result in results}):
        engine_results = [result for result in results if result["engine"] == engine_name]
        word_error_rates = [
            result["wer"]
            for result in engine_results
            if result["wer"] is not None
        ]
        variants = {}
        for variant in OCR_VARIANTS:
            variant_results = [
                result for result in engine_results if result["variant"] == variant
            ]
            if variant_results:
                variants[variant] = {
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
        summaries[engine_name] = {
            "sample_count": len(engine_results),
            "exact_match_count": sum(
                result["exact_match"] for result in engine_results
            ),
            "mean_cer": round(
                sum(result["cer"] for result in engine_results)
                / len(engine_results),
                4,
            ),
            "mean_wer": (
                round(sum(word_error_rates) / len(word_error_rates), 4)
                if word_error_rates
                else None
            ),
            "mean_inference_seconds": round(
                sum(result["elapsed_seconds"] for result in engine_results)
                / len(engine_results),
                3,
            ),
            "mean_confidence": (
                round(
                    sum(
                        result["confidence"]
                        for result in engine_results
                        if result["confidence"] is not None
                    )
                    / sum(
                        result["confidence"] is not None
                        for result in engine_results
                    ),
                    4,
                )
                if any(result["confidence"] is not None for result in engine_results)
                else None
            ),
            "variants": variants,
        }
    return summaries


def run_ocr_comparison(
    dataset: Path,
    image_directory: Path,
    limit_per_language: int,
    engine_names: list[str],
) -> dict[str, Any]:
    if limit_per_language < 1:
        raise ValueError("limit_per_language must be greater than zero")
    if not engine_names:
        raise ValueError("at least one OCR engine must be selected")
    unsupported = sorted(set(engine_names) - set(SUPPORTED_ENGINES))
    if unsupported:
        raise ValueError(f"unsupported OCR engines: {', '.join(unsupported)}")
    if len(set(engine_names)) != len(engine_names):
        raise ValueError("OCR engine names must be unique")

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

    engines = _load_engines(engine_names)
    results: list[dict[str, Any]] = []
    for record in records:
        available_engines = _engines_for_language(
            list(engines),
            record["language"],
        )
        for engine_name in available_engines:
            started = time.perf_counter()
            prediction, confidence = _recognize(
                engine_name,
                engines[engine_name],
                image_paths[record["id"]],
            )
            results.append({
                "record_id": record["id"],
                "language": record["language"],
                "engine": engine_name,
                "elapsed_seconds": round(time.perf_counter() - started, 3),
                "confidence": confidence,
                "variant": record["variant"],
                **_score(record, prediction),
            })

    package_versions = {
        distribution: version(distribution)
        for engine_name in engine_names
        for distribution in ENGINE_DISTRIBUTIONS[engine_name]
    }
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "device": "cpu",
            "package_versions": package_versions,
        },
        "dataset": str(dataset),
        "image_directory": str(image_directory),
        "base_record_count": len(base_records),
        "sample_count": len(records),
        "scope": (
            "synthetic, horizontal single-line speech-bubble crops; docTR is "
            "evaluated on English only, while English and Japanese are retained "
            "for engines with configured language support"
        ),
        "engines": _summarize(results),
        "results": results,
    }


def write_ocr_comparison_report(report: dict[str, Any], output: Path) -> None:
    write_report(report, output)
