"""Measure how Persian dialogue fits inside annotated speech-bubble boxes.

The fitter uses Pillow with RAQM so Persian shaping is correct. For each text it
tries the largest font size down to the smallest, wraps on spaces with measured
widths, and reports whether the wrapped block fits the padded bubble box.

Bubble boxes come from the tracked region annotation file; texts come from the
dialogue dataset's reference Persian lines.
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path
from typing import Any, Callable

from PIL import Image, ImageDraw, ImageFont, features

RAQM_UNAVAILABLE_REASON = (
    "This Pillow build has no libraqm support; install a RAQM-enabled build "
    "before measuring Persian bubble fit."
)


class BubbleFitError(ValueError):
    pass


def measure_text(
    text: str,
    font: ImageFont.FreeTypeFont,
) -> tuple[int, int]:
    """Return the rendered width and height of one line in pixels."""
    draw = ImageDraw.Draw(Image.new("L", (1, 1)))
    box = draw.textbbox(
        (0, 0), text, font=font, direction="rtl", language="fa"
    )
    return box[2] - box[0], box[3] - box[1]


def wrap_text(
    text: str,
    measure_width: Callable[[str], int],
    max_width: int,
) -> list[str]:
    """Greedy wrap on spaces. A single word wider than the box stays on its line."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if not current or measure_width(candidate) <= max_width:
            current = candidate
            continue
        lines.append(current)
        current = word
    if current:
        lines.append(current)
    return lines


def fit_text(
    text: str,
    font_path: Path,
    box_width: int,
    box_height: int,
    max_font_size: int = 32,
    min_font_size: int = 8,
    line_height_factor: float = 1.2,
    padding_px: int = 6,
) -> dict[str, Any]:
    """Return the largest font size whose wrapped text fits the padded box."""
    if not font_path.is_file():
        raise BubbleFitError(f"font file not found: {font_path}")
    if max_font_size < min_font_size:
        raise BubbleFitError("max_font_size must be >= min_font_size")
    inner_width = box_width - 2 * padding_px
    inner_height = box_height - 2 * padding_px
    if inner_width < 1 or inner_height < 1:
        raise BubbleFitError(
            f"box {box_width}x{box_height} is too small for {padding_px}px padding"
        )
    if not text.strip():
        raise BubbleFitError("text must not be empty")

    smallest: dict[str, Any] | None = None
    for size in range(max_font_size, min_font_size - 1, -1):
        font = ImageFont.truetype(
            str(font_path), size, layout_engine=ImageFont.Layout.RAQM
        )
        ascent, descent = font.getmetrics()
        line_height = max(1, round((ascent + descent) * line_height_factor))
        lines = wrap_text(text, lambda value: measure_text(value, font)[0], inner_width)
        line_widths = [measure_text(line, font)[0] for line in lines]
        text_width = max(line_widths)
        text_height = line_height * len(lines)
        result = {
            "font_size": size,
            "line_count": len(lines),
            "lines": lines,
            "line_widths": line_widths,
            "text_width": text_width,
            "text_height": text_height,
            "inner_width": inner_width,
            "inner_height": inner_height,
            "fits": text_width <= inner_width and text_height <= inner_height,
        }
        if result["fits"]:
            result["overflow_ratio"] = None
            return result
        result["overflow_ratio"] = round(
            max(text_width / inner_width, text_height / inner_height), 4
        )
        smallest = result

    assert smallest is not None
    return smallest


def load_bubble_boxes(annotation_path: Path) -> list[dict[str, Any]]:
    try:
        annotations = json.loads(annotation_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BubbleFitError(
            f"could not read annotation JSON {annotation_path}: {exc}"
        ) from exc
    if not isinstance(annotations, dict) or annotations.get("schema_version") != 1:
        raise BubbleFitError("annotation schema_version must be 1")

    boxes = []
    for page in annotations.get("images") or []:
        image_name = page.get("image", "")
        for bubble in page.get("bubbles") or []:
            left, top, right, bottom = bubble["bbox"]
            boxes.append({
                "bubble_id": bubble["id"],
                "image": image_name,
                "bbox": bubble["bbox"],
                "width": right - left,
                "height": bottom - top,
            })
    if not boxes:
        raise BubbleFitError("annotation file contains no bubble boxes")
    return boxes


def load_persian_texts(
    dataset_path: Path,
    limit: int | None = None,
) -> list[dict[str, str]]:
    try:
        raw_lines = dataset_path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise BubbleFitError(f"could not read dataset {dataset_path}: {exc}") from exc

    texts = []
    for line in raw_lines:
        if not line.strip():
            continue
        record = json.loads(line)
        persian = (record.get("reference_persian") or "").strip()
        if persian:
            texts.append({"id": record["id"], "text": persian})
        if limit is not None and len(texts) >= limit:
            break
    if not texts:
        raise BubbleFitError(f"dataset {dataset_path} has no reference_persian text")
    return texts


def run_bubble_fit(
    texts: list[dict[str, str]],
    boxes: list[dict[str, Any]],
    font_path: Path,
    max_font_size: int = 64,
    min_font_size: int = 8,
    padding_px: int = 6,
    readable_font_size: int = 18,
) -> dict[str, Any]:
    if not features.check_feature("raqm"):
        return {
            "raqm_available": False,
            "font": str(font_path),
            "skipped_reason": RAQM_UNAVAILABLE_REASON,
            "cases": [],
            "summary": None,
        }

    cases = []
    for text in texts:
        for box in boxes:
            fit = fit_text(
                text["text"],
                font_path,
                box["width"],
                box["height"],
                max_font_size=max_font_size,
                min_font_size=min_font_size,
                padding_px=padding_px,
            )
            cases.append({
                "text_id": text["id"],
                "text": text["text"],
                "bubble_id": box["bubble_id"],
                "image": box["image"],
                "box_width": box["width"],
                "box_height": box["height"],
                **fit,
            })

    fitted = [case for case in cases if case["fits"]]
    overflowed = [case for case in cases if not case["fits"]]
    fitted_sizes = [case["font_size"] for case in fitted]
    below_readable = [case for case in fitted if case["font_size"] < readable_font_size]
    return {
        "raqm_available": True,
        "font": str(font_path),
        "max_font_size": max_font_size,
        "min_font_size": min_font_size,
        "padding_px": padding_px,
        "readable_font_size": readable_font_size,
        "case_count": len(cases),
        "summary": {
            "fitted_count": len(fitted),
            "overflow_count": len(overflowed),
            "fitted_ratio": round(len(fitted) / len(cases), 4) if cases else None,
            "fitted_font_size_min": min(fitted_sizes) if fitted_sizes else None,
            "fitted_font_size_median": statistics.median(fitted_sizes)
            if fitted_sizes
            else None,
            "fitted_font_size_max": max(fitted_sizes) if fitted_sizes else None,
            "worst_overflow_ratio": max(
                (case["overflow_ratio"] or 0.0 for case in overflowed), default=None
            ),
            "capped_at_max_count": sum(
                1 for case in fitted if case["font_size"] == max_font_size
            ),
            "below_readable_count": len(below_readable),
            "below_readable_cases": [
                {
                    "text_id": case["text_id"],
                    "bubble_id": case["bubble_id"],
                    "font_size": case["font_size"],
                    "line_count": case["line_count"],
                }
                for case in below_readable
            ],
            "overflowing_cases": [
                {
                    "text_id": case["text_id"],
                    "bubble_id": case["bubble_id"],
                    "overflow_ratio": case["overflow_ratio"],
                    "line_count": case["line_count"],
                }
                for case in overflowed
            ],
        },
        "cases": cases,
    }
