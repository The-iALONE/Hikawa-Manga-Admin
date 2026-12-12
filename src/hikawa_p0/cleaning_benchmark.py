"""Compare OpenCV and LaMa inpainting for removing manga text.

Phase 0 needs evidence for the cleaning step: which method repaints a text
region without touching the artwork around it. This benchmark builds a mask
from the annotated text regions of a page, runs each method, and reports:

- how many pixels outside the mask the raw method output changed,
- how many pixels outside the mask changed after compositing only the masked
  area back onto the original (the production rule, always 0),
- how much dark ink remained inside the mask, as a proxy for text removal,
- the elapsed seconds per method.

LaMa runs in a separate interpreter because `simple-lama-inpainting` pins
numpy < 2, which conflicts with the main project environment.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

from .region_annotations import (
    SUPPORTED_REGION_LANGUAGES,
    region_language,
    validate_region_annotations,
)

DARK_PIXEL_THRESHOLD = 128
LIGHT_PIXEL_THRESHOLD = 200
OPENCV_METHODS = {
    "opencv-telea": cv2.INPAINT_TELEA,
    "opencv-ns": cv2.INPAINT_NS,
}
ALL_METHODS = ("opencv-telea", "opencv-ns", "lama")


class CleaningBenchmarkError(ValueError):
    pass


class InpaintingUnavailableError(RuntimeError):
    pass


def normalize_languages(input_languages: list[str] | None) -> set[str] | None:
    """Return the requested source languages as a lowercase set, or None."""
    if input_languages is None:
        return None
    languages = {
        str(language).strip().lower()
        for language in input_languages
        if str(language).strip()
    }
    if not languages:
        raise CleaningBenchmarkError("at least one input language is required")
    unknown = sorted(languages - set(SUPPORTED_REGION_LANGUAGES))
    if unknown:
        raise CleaningBenchmarkError(
            "unsupported input language(s): "
            + ", ".join(unknown)
            + "; supported: "
            + ", ".join(SUPPORTED_REGION_LANGUAGES)
        )
    return languages


def load_cleaning_pages(
    annotation_path: Path,
    image_root: Path,
    input_languages: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Return one entry per page: image path plus the text boxes to clean.

    When ``input_languages`` is given, only text regions written in those
    languages are cleaned. A Japanese sound effect on the artwork stays
    untouched when the admin selects English-only input, which keeps the
    original lettering. Regions with no declared language are skipped rather
    than guessed.
    """
    languages = normalize_languages(input_languages)
    validation = validate_region_annotations(annotation_path, image_root)
    pages = []
    skipped_regions = []
    for validated in validation["pages"]:
        page = validated["page"]
        selected = []
        skipped = []
        for region in page["text_regions"]:
            language = region_language(region)
            if languages is not None and language not in languages:
                reason = (
                    "language_unknown" if language is None else "language_not_selected"
                )
                skipped.append({
                    "id": region["id"],
                    "kind": region["kind"],
                    "language": language,
                    "reason": reason,
                })
                skipped_regions.append({
                    "image": validated["image"],
                    "id": region["id"],
                    "kind": region["kind"],
                    "language": language,
                    "reason": reason,
                })
                continue
            selected.append(region)
        if not selected and not skipped:
            continue
        pages.append({
            "image": validated["image"],
            "path": validated["source_path"],
            "width": validated["width"],
            "height": validated["height"],
            "region_ids": [region["id"] for region in selected],
            "boxes": [region["bbox"] for region in selected],
            "skipped_regions": skipped,
        })
    if not any(page["boxes"] for page in pages):
        if languages is None:
            raise CleaningBenchmarkError(
                "annotation file has no page with text_regions to clean"
            )
        raise CleaningBenchmarkError(
            "no text region matches input language "
            + "/".join(sorted(languages))
            + "; tag each text_region with its language (for example "
            '"language": "en" or "ja") before cleaning'
        )
    return pages


def build_mask(
    width: int,
    height: int,
    boxes: list[list[int]],
    margin: int = 3,
) -> np.ndarray:
    """Return a uint8 mask (255 = repaint) covering the boxes plus a margin."""
    if width < 1 or height < 1:
        raise CleaningBenchmarkError("mask size must be positive")
    if margin < 0:
        raise CleaningBenchmarkError("margin must be >= 0")

    mask = np.zeros((height, width), dtype=np.uint8)
    for box in boxes:
        left, top, right, bottom = box
        mask[max(0, top):min(height, bottom), max(0, left):min(width, right)] = 255
    if margin:
        kernel_size = 2 * margin + 1
        kernel = cv2.getStructuringElement(
            cv2.MORPH_RECT, (kernel_size, kernel_size)
        )
        mask = cv2.dilate(mask, kernel)
    return mask


def _tone_fractions(image_rgb: np.ndarray, mask: np.ndarray) -> tuple[float, float]:
    """Return the dark and light pixel fractions inside the mask.

    Dark text on a light bubble shows up as a dark fraction; white text on a
    black panel shows up as a light fraction. Measuring both keeps the score
    usable for both lettering styles.
    """
    selected = mask > 0
    if not selected.any():
        return 0.0, 0.0
    gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)[selected]
    return (
        float((gray < DARK_PIXEL_THRESHOLD).mean()),
        float((gray > LIGHT_PIXEL_THRESHOLD).mean()),
    )


def _drop_ratio(before: float, after: float) -> float | None:
    if before == 0.0:
        return None
    return round((before - after) / before, 4)


def evaluate_result(
    original_rgb: np.ndarray,
    processed_rgb: np.ndarray,
    mask: np.ndarray,
) -> dict[str, Any]:
    """Measure how a processed image differs from the original."""
    if original_rgb.shape != processed_rgb.shape:
        raise CleaningBenchmarkError("processed image must match the original size")

    outside = mask == 0
    raw_changed = int(np.any(original_rgb != processed_rgb, axis=2)[outside].sum())
    composited = original_rgb.copy()
    composited[mask > 0] = processed_rgb[mask > 0]
    composited_changed = int(
        np.any(original_rgb != composited, axis=2)[outside].sum()
    )
    dark_before, light_before = _tone_fractions(original_rgb, mask)
    dark_after, light_after = _tone_fractions(composited, mask)
    dark_drop = _drop_ratio(dark_before, dark_after)
    light_drop = _drop_ratio(light_before, light_after)
    drops = [value for value in (dark_drop, light_drop) if value is not None]
    return {
        "raw_changed_outside_mask_pixels": raw_changed,
        "composited_changed_outside_mask_pixels": composited_changed,
        "dark_fraction_before": round(dark_before, 4),
        "dark_fraction_after": round(dark_after, 4),
        "light_fraction_before": round(light_before, 4),
        "light_fraction_after": round(light_after, 4),
        "removed_ink_ratio": dark_drop,
        "removed_light_ratio": light_drop,
        "text_removal_ratio": max(drops) if drops else None,
    }


def run_opencv_inpaint(
    image_rgb: np.ndarray,
    mask: np.ndarray,
    method: str,
    radius: int = 3,
) -> np.ndarray:
    """Inpaint with one OpenCV method and return an RGB array."""
    if method not in OPENCV_METHODS:
        raise CleaningBenchmarkError(f"unknown OpenCV method {method!r}")
    if radius < 1:
        raise CleaningBenchmarkError("radius must be >= 1")
    bgr = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)
    filled = cv2.inpaint(bgr, mask, radius, OPENCV_METHODS[method])
    return cv2.cvtColor(filled, cv2.COLOR_BGR2RGB)


def run_lama(
    image_path: Path,
    mask: np.ndarray,
    working_directory: Path,
    lama_python: Path | None,
    lama_script: Path,
    timeout_seconds: int = 600,
) -> tuple[np.ndarray, float]:
    """Run LaMa in its own interpreter and return the RGB array plus seconds."""
    if lama_python is None or not lama_python.is_file():
        raise InpaintingUnavailableError(
            "LaMa interpreter not found; create .venv-lama and install "
            "simple-lama-inpainting, or pass --lama-python"
        )
    working_directory.mkdir(parents=True, exist_ok=True)
    mask_path = working_directory / "lama-mask.png"
    output_path = working_directory / "lama-result.png"
    Image.fromarray(mask).save(mask_path, format="PNG")

    started = time.perf_counter()
    completed = subprocess.run(
        [
            str(lama_python),
            str(lama_script),
            "--image",
            str(image_path),
            "--mask",
            str(mask_path),
            "--output",
            str(output_path),
        ],
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
    )
    elapsed = time.perf_counter() - started
    if completed.returncode != 0:
        raise InpaintingUnavailableError(
            f"LaMa helper failed with exit {completed.returncode}: "
            f"{completed.stderr.strip()[-500:]}"
        )
    return np.asarray(Image.open(output_path).convert("RGB")), elapsed


def _preview_strip(
    crops: list[Image.Image],
    labels: list[str],
) -> Image.Image:
    """Stack labelled crops on one row."""
    margin = 8
    label_height = 22
    width = sum(crop.width for crop in crops) + margin * (len(crops) + 1)
    height = max(crop.height for crop in crops) + label_height + margin * 2
    strip = Image.new("RGB", (width, height), "#f2f2f2")
    from PIL import ImageDraw

    draw = ImageDraw.Draw(strip)
    offset = margin
    for crop, label in zip(crops, labels):
        draw.text((offset, margin), label, fill="black")
        strip.paste(crop, (offset, margin + label_height))
        offset += crop.width + margin
    return strip


def _region_crops(
    image_rgb: np.ndarray,
    boxes: list[list[int]],
    pad: int = 6,
) -> list[tuple[list[int], Image.Image]]:
    height, width = image_rgb.shape[:2]
    crops = []
    for box in boxes:
        left, top, right, bottom = box
        limits = (
            max(0, left - pad),
            max(0, top - pad),
            min(width, right + pad),
            min(height, bottom + pad),
        )
        crops.append((list(limits), Image.fromarray(image_rgb).crop(limits)))
    return crops


def run_cleaning_benchmark(
    pages: list[dict[str, Any]],
    methods: list[str],
    preview_directory: Path,
    lama_python: Path | None,
    lama_script: Path,
    margin: int = 3,
    radius: int = 3,
    input_languages: list[str] | None = None,
) -> dict[str, Any]:
    """Run every method on every page and return the report."""
    unknown = [name for name in methods if name not in ALL_METHODS]
    if unknown:
        raise CleaningBenchmarkError(f"unknown methods: {', '.join(unknown)}")
    if not methods:
        raise CleaningBenchmarkError("at least one method is required")

    preview_directory.mkdir(parents=True, exist_ok=True)
    report_methods: dict[str, Any] = {}
    unavailable: dict[str, str] = {}
    pages_without_regions = []
    skipped_regions = []
    for page in pages:
        skipped_regions.extend(page["skipped_regions"])

    for method in methods:
        page_results = []
        for page in pages:
            if not page["boxes"]:
                if page["image"] not in pages_without_regions:
                    pages_without_regions.append(page["image"])
                continue
            image = Image.open(page["path"]).convert("RGB")
            original = np.asarray(image)
            mask = build_mask(page["width"], page["height"], page["boxes"], margin)
            masked_pixels = int((mask > 0).sum())

            started = time.perf_counter()
            try:
                if method == "lama":
                    processed, elapsed = run_lama(
                        page["path"],
                        mask,
                        preview_directory / "work",
                        lama_python,
                        lama_script,
                    )
                else:
                    processed = run_opencv_inpaint(original, mask, method, radius)
                    elapsed = time.perf_counter() - started
            except InpaintingUnavailableError as exc:
                unavailable[method] = str(exc)
                break

            if processed.shape != original.shape:
                raise CleaningBenchmarkError(
                    f"{method} returned {processed.shape} for {page['image']} "
                    f"with {original.shape}"
                )
            metrics = evaluate_result(original, processed, mask)

            crops = _region_crops(original, page["boxes"])
            filled_crops = _region_crops(processed, page["boxes"])
            rows = []
            for (_box, original_crop), (_filled_box, filled_crop) in zip(
                crops, filled_crops
            ):
                rows.append(_preview_strip(
                    [original_crop, filled_crop], ["original", method]
                ))
            preview_height = sum(row.height for row in rows)
            preview_width = max(row.width for row in rows)
            preview = Image.new("RGB", (preview_width, preview_height), "#f2f2f2")
            offset = 0
            for row in rows:
                preview.paste(row, (0, offset))
                offset += row.height
            preview_name = f"{method}-{Path(page['image']).stem}.png"
            preview.save(preview_directory / preview_name, format="PNG")

            page_results.append({
                "image": page["image"],
                "region_count": len(page["boxes"]),
                "masked_pixels": masked_pixels,
                "seconds": round(elapsed, 3),
                "preview": str(preview_directory / preview_name),
                **metrics,
            })
        if page_results and method not in unavailable:
            report_methods[method] = {
                "page_count": len(page_results),
                "summary": {
                    "raw_changed_outside_mask_pixels": max(
                        result["raw_changed_outside_mask_pixels"]
                        for result in page_results
                    ),
                    "composited_changed_outside_mask_pixels": max(
                        result["composited_changed_outside_mask_pixels"]
                        for result in page_results
                    ),
                    "mean_text_removal_ratio": round(
                        float(np.mean([
                            result["text_removal_ratio"] or 0.0
                            for result in page_results
                        ])), 4
                    ),
                    "mean_seconds_per_page": round(
                        float(np.mean([result["seconds"] for result in page_results])),
                        3,
                    ),
                },
                "pages": page_results,
            }

    languages = normalize_languages(input_languages)
    return {
        "margin_px": margin,
        "radius": radius,
        "input_languages": sorted(languages) if languages else None,
        "pages_without_selected_regions": pages_without_regions,
        "skipped_regions": skipped_regions,
        "dark_pixel_threshold": DARK_PIXEL_THRESHOLD,
        "light_pixel_threshold": LIGHT_PIXEL_THRESHOLD,
        "methods": report_methods,
        "unavailable": unavailable,
    }


def write_cleaning_report(report: dict[str, Any], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def default_lama_script() -> Path:
    return Path(__file__).resolve().parents[2] / "benchmarks" / "lama_inpaint.py"


if __name__ == "__main__":  # pragma: no cover
    print("use the hikawa-p0 cleaning-benchmark command", file=sys.stderr)
