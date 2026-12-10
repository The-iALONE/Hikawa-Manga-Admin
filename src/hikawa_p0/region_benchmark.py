import platform
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont, __version__ as pillow_version

from .benchmark import write_report
from .ocr_poc import FONT_PATHS, _load_records


PAGE_SIZE = (760, 960)
REGION_SIZE = (320, 270)
REGION_SLOTS = [
    (35, 35),
    (405, 35),
    (35, 345),
    (405, 345),
    (35, 655),
    (405, 655),
]
READING_MODES = ("horizontal_ltr", "horizontal_rtl", "vertical_rtl")


def intersection_over_union(
    first: tuple[int, int, int, int],
    second: tuple[int, int, int, int],
) -> float:
    left = max(first[0], second[0])
    top = max(first[1], second[1])
    right = min(first[2], second[2])
    bottom = min(first[3], second[3])
    intersection = max(0, right - left) * max(0, bottom - top)
    if intersection == 0:
        return 0.0
    first_area = max(0, first[2] - first[0]) * max(0, first[3] - first[1])
    second_area = max(0, second[2] - second[0]) * max(0, second[3] - second[1])
    return intersection / (first_area + second_area - intersection)


def _match_boxes(
    predicted: list[tuple[int, int, int, int]],
    expected: list[tuple[int, int, int, int]],
    threshold: float,
) -> list[tuple[int, int, float]]:
    overlaps = [
        [intersection_over_union(prediction, reference) for reference in expected]
        for prediction in predicted
    ]
    candidates = [
        [
            reference_index
            for reference_index, overlap in sorted(
                enumerate(prediction_overlaps),
                key=lambda item: item[1],
                reverse=True,
            )
            if overlap >= threshold
        ]
        for prediction_overlaps in overlaps
    ]
    reference_to_prediction: dict[int, int] = {}

    def assign(prediction_index: int, seen_references: set[int]) -> bool:
        for reference_index in candidates[prediction_index]:
            if reference_index in seen_references:
                continue
            seen_references.add(reference_index)
            current_prediction = reference_to_prediction.get(reference_index)
            if current_prediction is None or assign(current_prediction, seen_references):
                reference_to_prediction[reference_index] = prediction_index
                return True
        return False

    prediction_order = sorted(
        range(len(predicted)),
        key=lambda index: max(overlaps[index], default=0.0),
        reverse=True,
    )
    for prediction_index in prediction_order:
        assign(prediction_index, set())
    return sorted(
        [
            (prediction_index, reference_index, overlaps[prediction_index][reference_index])
            for reference_index, prediction_index in reference_to_prediction.items()
        ],
        key=lambda match: match[0],
    )


def _box_metrics(
    predicted: list[tuple[int, int, int, int]],
    expected: list[tuple[int, int, int, int]],
    threshold: float,
) -> dict[str, Any]:
    matches = _match_boxes(predicted, expected, threshold)
    true_positives = len(matches)
    false_positives = len(predicted) - true_positives
    false_negatives = len(expected) - true_positives
    precision = true_positives / len(predicted) if predicted else 0.0
    recall = true_positives / len(expected) if expected else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )
    merged = 0
    for prediction in predicted:
        covered = 0
        for reference in expected:
            if intersection_over_union(prediction, reference) == 0:
                continue
            intersection = (
                max(0, min(prediction[2], reference[2]) - max(prediction[0], reference[0]))
                * max(0, min(prediction[3], reference[3]) - max(prediction[1], reference[1]))
            )
            area = max(1, (reference[2] - reference[0]) * (reference[3] - reference[1]))
            if intersection / area >= 0.5:
                covered += 1
        if covered > 1:
            merged += 1
    return {
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "false_merge_count": merged,
        "false_merge_rate": round(merged / len(expected), 4) if expected else 0.0,
    }


def _text_lines(text: str, draw: ImageDraw.ImageDraw, font: ImageFont.FreeTypeFont, width: int) -> list[str]:
    words = text.split()
    if not words:
        return [text]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        bounds = draw.textbbox((0, 0), candidate, font=font)
        if bounds[2] - bounds[0] <= width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _draw_region_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    language: str,
    mode: str,
    box: tuple[int, int, int, int],
) -> tuple[tuple[int, int, int, int], list[tuple[int, int, int, int]]]:
    font_name = "tahoma" if language == "en" else "yugothic"
    font_path = FONT_PATHS[font_name]
    if not font_path.is_file():
        raise FileNotFoundError(f"required benchmark font not found: {font_path}")

    left, top, right, bottom = box
    available_width = right - left - 72
    available_height = bottom - top - 72
    color = "#111111"
    bounds: list[tuple[int, int, int, int]] = []
    line_boxes: list[tuple[int, int, int, int]] = []

    if mode == "vertical_rtl":
        font_size = 27
        while font_size >= 18:
            font = ImageFont.truetype(str(font_path), font_size)
            columns = [text[index:index + 8] for index in range(0, len(text), 8)]
            if len(columns) * (font_size + 8) <= available_width:
                break
            font_size -= 1
        else:
            raise ValueError(f"Japanese text does not fit synthetic region: {text!r}")

        column_width = font_size + 8
        column_height = len(columns[0]) * (font_size + 4)
        start_x = (left + right - len(columns) * column_width) // 2
        start_y = (top + bottom - column_height) // 2
        for column_index, column in enumerate(columns):
            x = start_x + (len(columns) - column_index - 1) * column_width
            column_bounds = []
            for char_index, character in enumerate(column):
                y = start_y + char_index * (font_size + 4)
                char_bounds = draw.textbbox((x, y), character, font=font)
                draw.text((x, y), character, fill=color, font=font)
                bounds.append(char_bounds)
                column_bounds.append(char_bounds)
            line_boxes.append((
                min(item[0] for item in column_bounds),
                min(item[1] for item in column_bounds),
                max(item[2] for item in column_bounds),
                max(item[3] for item in column_bounds),
            ))
    else:
        font_size = 28
        while font_size >= 18:
            font = ImageFont.truetype(str(font_path), font_size)
            lines = _text_lines(text, draw, font, available_width)
            line_bounds = [draw.textbbox((0, 0), line, font=font) for line in lines]
            line_heights = [line[3] - line[1] for line in line_bounds]
            total_height = sum(line_heights) + 6 * (len(lines) - 1)
            if total_height <= available_height:
                break
            font_size -= 1
        else:
            raise ValueError(f"text does not fit synthetic region: {text!r}")

        y = (top + bottom - total_height) // 2
        for line, line_box, line_height in zip(lines, line_bounds, line_heights):
            line_width = line_box[2] - line_box[0]
            x = (left + right - line_width) // 2 - line_box[0]
            draw_y = y - line_box[1]
            drawn_bounds = draw.textbbox((x, draw_y), line, font=font)
            draw.text((x, draw_y), line, fill=color, font=font)
            bounds.append(drawn_bounds)
            line_boxes.append(drawn_bounds)
            y += line_height + 6

    text_box = (
        min(item[0] for item in bounds),
        min(item[1] for item in bounds),
        max(item[2] for item in bounds),
        max(item[3] for item in bounds),
    )
    return text_box, line_boxes


def _ordered_slots(mode: str) -> list[tuple[int, int]]:
    slots = list(REGION_SLOTS)
    if mode == "horizontal_ltr":
        return sorted(slots, key=lambda point: (point[1], point[0]))
    if mode == "horizontal_rtl":
        return sorted(slots, key=lambda point: (point[1], -point[0]))
    if mode == "vertical_rtl":
        return sorted(slots, key=lambda point: (-point[0], point[1]))
    raise ValueError(f"unsupported reading mode: {mode}")


def _make_pages(
    records: list[dict[str, str]],
    image_directory: Path,
) -> list[dict[str, Any]]:
    by_language = {
        language: [record for record in records if record["language"] == language]
        for language in ("en", "ja")
    }
    pages: list[dict[str, Any]] = []
    for language in ("en", "ja"):
        language_records = by_language[language]
        for group_index in range(0, len(language_records), len(REGION_SLOTS)):
            group = language_records[group_index:group_index + len(REGION_SLOTS)]
            page_number = len(pages) + 1
            if language == "en":
                mode = "horizontal_ltr"
            elif (group_index // len(REGION_SLOTS)) % 2:
                mode = "horizontal_rtl"
            else:
                mode = "vertical_rtl"

            image = Image.new("RGB", PAGE_SIZE, "#dddddd")
            draw = ImageDraw.Draw(image)
            draw.line((380, 20, 380, 940), fill="#777777", width=3)
            draw.line((20, 325, 740, 325), fill="#777777", width=3)
            draw.line((20, 635, 740, 635), fill="#777777", width=3)

            regions = []
            for order, (record, (left, top)) in enumerate(zip(group, _ordered_slots(mode))):
                box = (left, top, left + REGION_SIZE[0], top + REGION_SIZE[1])
                shape = order % 3
                if shape == 0:
                    draw.ellipse(box, fill="#ffffff", outline="#555555", width=4)
                elif shape == 1:
                    draw.rounded_rectangle(
                        box,
                        radius=36,
                        fill="#ffffff",
                        outline="#555555",
                        width=4,
                    )
                else:
                    draw.rounded_rectangle(
                        box,
                        radius=12,
                        fill="#ffffff",
                        outline="#555555",
                        width=4,
                    )
                text_box, text_line_boxes = _draw_region_text(
                    draw,
                    record["text"],
                    language,
                    mode,
                    box,
                )
                regions.append({
                    "id": record["id"],
                    "text": record["text"],
                    "language": language,
                    "kind": "speech_bubble" if shape < 2 else "caption_box",
                    "reading_order": order,
                    "bbox": list(box),
                    "text_bbox": list(text_box),
                    "text_line_boxes": [list(line_box) for line_box in text_line_boxes],
                })

            image_path = image_directory / f"synthetic-page-{page_number:03d}.png"
            image_path.parent.mkdir(parents=True, exist_ok=True)
            image.save(image_path, format="PNG")
            pages.append({
                "id": f"synthetic-page-{page_number:03d}",
                "language": language,
                "reading_mode": mode,
                "image": image_path,
                "regions": regions,
            })
    return pages


def _detect_bubbles(image: Image.Image) -> list[tuple[int, int, int, int]]:
    grayscale = image.convert("L")
    width, height = grayscale.size
    pixels = grayscale.tobytes()
    visited = bytearray(width * height)
    boxes = []
    for start in range(width * height):
        if visited[start] or pixels[start] < 250:
            continue
        visited[start] = 1
        stack = [start]
        min_x = max_x = start % width
        min_y = max_y = start // width
        count = 0
        while stack:
            index = stack.pop()
            x = index % width
            y = index // width
            count += 1
            min_x = min(min_x, x)
            max_x = max(max_x, x)
            min_y = min(min_y, y)
            max_y = max(max_y, y)
            neighbors = []
            if x:
                neighbors.append(index - 1)
            if x + 1 < width:
                neighbors.append(index + 1)
            if y:
                neighbors.append(index - width)
            if y + 1 < height:
                neighbors.append(index + width)
            for neighbor in neighbors:
                if not visited[neighbor] and pixels[neighbor] >= 250:
                    visited[neighbor] = 1
                    stack.append(neighbor)
        if count >= 1_000 and max_x - min_x >= 50 and max_y - min_y >= 50:
            boxes.append((
                max(0, min_x - 4),
                max(0, min_y - 4),
                min(width, max_x + 5),
                min(height, max_y + 5),
            ))
    return boxes


def _detect_text_box(
    image: Image.Image,
    bubble: tuple[int, int, int, int],
) -> tuple[int, int, int, int] | None:
    grayscale = image.convert("L")
    pixels = grayscale.tobytes()
    width, height = grayscale.size
    left = max(0, bubble[0] + 14)
    top = max(0, bubble[1] + 14)
    right = min(width, bubble[2] - 14)
    bottom = min(height, bubble[3] - 14)
    dark_pixels = []
    for y in range(top, bottom):
        row_offset = y * width
        for x in range(left, right):
            if pixels[row_offset + x] < 40:
                dark_pixels.append((x, y))
    if not dark_pixels:
        return None
    return (
        min(point[0] for point in dark_pixels),
        min(point[1] for point in dark_pixels),
        max(point[0] for point in dark_pixels) + 1,
        max(point[1] for point in dark_pixels) + 1,
    )


def _detect_easyocr_text_lines(
    reader: Any,
    image_path: Path,
) -> list[tuple[int, int, int, int]]:
    horizontal_groups, free_groups = reader.detect(str(image_path), min_size=3)
    boxes = []
    if horizontal_groups:
        for x_min, x_max, y_min, y_max in horizontal_groups[0]:
            boxes.append((int(x_min), int(y_min), int(x_max), int(y_max)))
    if free_groups:
        for polygon in free_groups[0]:
            points = [(int(point[0]), int(point[1])) for point in polygon]
            if points:
                boxes.append((
                    min(point[0] for point in points),
                    min(point[1] for point in points),
                    max(point[0] for point in points),
                    max(point[1] for point in points),
                ))
    return boxes


def _interval_gap(
    first_start: int,
    first_end: int,
    second_start: int,
    second_end: int,
) -> int:
    if first_end < second_start:
        return second_start - first_end
    if second_end < first_start:
        return first_start - second_end
    return 0


def _group_text_lines(
    boxes: list[tuple[int, int, int, int]],
    mode: str,
) -> list[tuple[int, int, int, int]]:
    parents = list(range(len(boxes)))

    def find(index: int) -> int:
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    def union(first: int, second: int) -> None:
        first_root = find(first)
        second_root = find(second)
        if first_root != second_root:
            parents[second_root] = first_root

    for first_index, first in enumerate(boxes):
        first_width = first[2] - first[0]
        first_height = first[3] - first[1]
        for second_index in range(first_index + 1, len(boxes)):
            second = boxes[second_index]
            second_width = second[2] - second[0]
            second_height = second[3] - second[1]
            horizontal_gap = _interval_gap(
                first[0],
                first[2],
                second[0],
                second[2],
            )
            vertical_gap = _interval_gap(
                first[1],
                first[3],
                second[1],
                second[3],
            )
            if mode.startswith("horizontal_"):
                line_height = max(first_height, second_height)
                horizontal_overlap = max(
                    0,
                    min(first[2], second[2]) - max(first[0], second[0]),
                )
                overlap_ratio = horizontal_overlap / max(
                    1,
                    min(first_width, second_width),
                )
                same_line = vertical_gap == 0 and horizontal_gap <= 0.5 * line_height
                adjacent_lines = (
                    vertical_gap <= 0.75 * line_height
                    and overlap_ratio >= 0.25
                )
                should_merge = same_line or adjacent_lines
            elif mode == "vertical_rtl":
                column_width = max(first_width, second_width)
                vertical_overlap = max(
                    0,
                    min(first[3], second[3]) - max(first[1], second[1]),
                )
                overlap_ratio = vertical_overlap / max(
                    1,
                    min(first_height, second_height),
                )
                same_column = horizontal_gap == 0 and vertical_gap <= 0.5 * column_width
                adjacent_columns = (
                    horizontal_gap <= 0.75 * column_width
                    and overlap_ratio >= 0.25
                )
                should_merge = same_column or adjacent_columns
            else:
                raise ValueError(f"unsupported reading mode: {mode}")
            if should_merge:
                union(first_index, second_index)

    groups: dict[int, list[tuple[int, int, int, int]]] = {}
    for index, box in enumerate(boxes):
        groups.setdefault(find(index), []).append(box)
    return [
        (
            min(box[0] for box in group),
            min(box[1] for box in group),
            max(box[2] for box in group),
            max(box[3] for box in group),
        )
        for group in groups.values()
    ]


def _group_text_lines_by_bubble(
    text_lines: list[tuple[int, int, int, int]],
    bubbles: list[tuple[int, int, int, int]],
) -> list[tuple[int, int, int, int]]:
    assigned_lines: list[list[tuple[int, int, int, int]]] = [
        [] for _ in bubbles
    ]
    unassigned_lines = []
    for line in text_lines:
        center_x = (line[0] + line[2]) / 2
        center_y = (line[1] + line[3]) / 2
        containing_bubbles = [
            index
            for index, bubble in enumerate(bubbles)
            if bubble[0] <= center_x <= bubble[2]
            and bubble[1] <= center_y <= bubble[3]
        ]
        if not containing_bubbles:
            unassigned_lines.append(line)
            continue
        bubble_index = min(
            containing_bubbles,
            key=lambda index: (
                (bubbles[index][2] - bubbles[index][0])
                * (bubbles[index][3] - bubbles[index][1])
            ),
        )
        assigned_lines[bubble_index].append(line)

    grouped = [
        (
            min(line[0] for line in lines),
            min(line[1] for line in lines),
            max(line[2] for line in lines),
            max(line[3] for line in lines),
        )
        for lines in assigned_lines
        if lines
    ]
    grouped.extend(unassigned_lines)
    return grouped


def _grouped_region_order_boxes(
    groups: list[tuple[int, int, int, int]],
    bubbles: list[tuple[int, int, int, int]],
) -> list[tuple[int, int, int, int]]:
    order_boxes = []
    for group in groups:
        center_x = (group[0] + group[2]) / 2
        center_y = (group[1] + group[3]) / 2
        containing_bubbles = [
            bubble
            for bubble in bubbles
            if bubble[0] <= center_x <= bubble[2]
            and bubble[1] <= center_y <= bubble[3]
        ]
        if containing_bubbles:
            order_boxes.append(min(
                containing_bubbles,
                key=lambda bubble: (
                    (bubble[2] - bubble[0]) * (bubble[3] - bubble[1])
                ),
            ))
        else:
            order_boxes.append(group)
    return order_boxes


def _reading_order(
    boxes: list[tuple[int, int, int, int]],
    mode: str,
) -> list[int]:
    def center(box: tuple[int, int, int, int]) -> tuple[float, float]:
        return ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)

    if mode == "horizontal_ltr":
        return sorted(range(len(boxes)), key=lambda index: (center(boxes[index])[1], center(boxes[index])[0]))
    if mode == "horizontal_rtl":
        return sorted(range(len(boxes)), key=lambda index: (center(boxes[index])[1], -center(boxes[index])[0]))
    if mode == "vertical_rtl":
        return sorted(range(len(boxes)), key=lambda index: (-center(boxes[index])[0], center(boxes[index])[1]))
    raise ValueError(f"unsupported reading mode: {mode}")


def _reading_metrics(
    predicted: list[tuple[int, int, int, int]],
    expected: list[tuple[int, int, int, int]],
    mode: str,
    threshold: float,
    predicted_order_boxes: list[tuple[int, int, int, int]] | None = None,
) -> dict[str, Any]:
    matches = _match_boxes(predicted, expected, threshold)
    prediction_to_reference = {
        prediction_index: reference_index
        for prediction_index, reference_index, _ in matches
    }
    ordered_predictions = _reading_order(
        predicted_order_boxes if predicted_order_boxes is not None else predicted,
        mode,
    )
    observed_order = [
        prediction_to_reference[index]
        for index in ordered_predictions
        if index in prediction_to_reference
    ]
    exact = observed_order == list(range(len(expected))) and len(predicted) == len(expected)
    pair_count = len(observed_order) * (len(observed_order) - 1) // 2
    concordant_pairs = sum(
        observed_order[first] < observed_order[second]
        for first in range(len(observed_order))
        for second in range(first + 1, len(observed_order))
    )
    return {
        "exact": exact,
        "matched_region_count": len(matches),
        "pairwise_accuracy": round(
            concordant_pairs / pair_count if pair_count else 1.0,
            4,
        ),
    }


def _reading_order_summary(results: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "page_exact_count": sum(result["exact"] for result in results),
        "page_count": len(results),
        "page_exact_accuracy": round(
            sum(result["exact"] for result in results) / len(results),
            4,
        ) if results else 0.0,
        "mean_pairwise_accuracy": round(
            sum(result["pairwise_accuracy"] for result in results) / len(results),
            4,
        ) if results else 0.0,
    }


def _aggregate_box_metrics(
    pages: list[dict[str, Any]],
    predicted_key: str,
    expected_key: str,
    threshold: float,
) -> dict[str, Any]:
    page_metrics = [
        _box_metrics(
            [tuple(box) for box in page[predicted_key] if box is not None],
            [tuple(region[expected_key]) for region in page["ground_truth"]],
            threshold,
        )
        for page in pages
    ]
    true_positives = sum(metrics["true_positives"] for metrics in page_metrics)
    false_positives = sum(metrics["false_positives"] for metrics in page_metrics)
    false_negatives = sum(metrics["false_negatives"] for metrics in page_metrics)
    expected_count = true_positives + false_negatives
    predicted_count = true_positives + false_positives
    precision = true_positives / predicted_count if predicted_count else 0.0
    recall = true_positives / expected_count if expected_count else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )
    merged = sum(metrics["false_merge_count"] for metrics in page_metrics)
    return {
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "false_merge_count": merged,
        "false_merge_rate": round(merged / expected_count, 4) if expected_count else 0.0,
    }


def _aggregate_easyocr_line_metrics(
    pages: list[dict[str, Any]],
    threshold: float,
) -> dict[str, Any]:
    page_metrics = [
        _box_metrics(
            [tuple(box) for box in page["predicted_easyocr_line_boxes"]],
            [
                tuple(box)
                for region in page["ground_truth"]
                for box in region["text_line_boxes"]
            ],
            threshold,
        )
        for page in pages
    ]
    true_positives = sum(metrics["true_positives"] for metrics in page_metrics)
    false_positives = sum(metrics["false_positives"] for metrics in page_metrics)
    false_negatives = sum(metrics["false_negatives"] for metrics in page_metrics)
    predicted_count = true_positives + false_positives
    expected_count = true_positives + false_negatives
    precision = true_positives / predicted_count if predicted_count else 0.0
    recall = true_positives / expected_count if expected_count else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )
    merged = sum(metrics["false_merge_count"] for metrics in page_metrics)
    return {
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "false_merge_count": merged,
        "false_merge_rate": round(merged / expected_count, 4) if expected_count else 0.0,
    }


def run_region_benchmark(
    dataset: Path,
    image_directory: Path,
    limit_per_language: int,
    iou_threshold: float = 0.5,
    include_easyocr: bool = False,
) -> dict[str, Any]:
    if limit_per_language < 1:
        raise ValueError("limit_per_language must be greater than zero")
    if not 0 < iou_threshold <= 1:
        raise ValueError("iou_threshold must be greater than zero and at most one")

    records = _load_records(dataset, limit_per_language)
    pages = _make_pages(records, image_directory)
    readers: dict[str, Any] = {}
    initialization_seconds: dict[str, float] = {}
    if include_easyocr:
        try:
            import easyocr
        except ImportError as exc:
            raise RuntimeError(
                "EasyOCR is required for full-page text detection; "
                'install the "ocr" optional dependencies.'
            ) from exc
        for language in sorted({record["language"] for record in records}):
            started = time.perf_counter()
            readers[language] = easyocr.Reader(
                [language],
                gpu=False,
                verbose=False,
            )
            initialization_seconds[language] = round(
                time.perf_counter() - started,
                3,
            )

    page_results = []
    reading_results = []
    easyocr_reading_results = []
    proximity_reading_results = []
    for page in pages:
        with Image.open(page["image"]) as opened:
            image = opened.convert("RGB")
        bubble_boxes = _detect_bubbles(image)
        bubble_boxes.sort(key=lambda box: (box[1], box[0]))
        text_boxes = [_detect_text_box(image, bubble) for bubble in bubble_boxes]
        expected_bubbles = [tuple(region["bbox"]) for region in page["regions"]]
        expected_text = [tuple(region["text_bbox"]) for region in page["regions"]]
        bubble_metrics = _box_metrics(bubble_boxes, expected_bubbles, iou_threshold)
        text_metrics = _box_metrics(
            [box for box in text_boxes if box is not None],
            expected_text,
            iou_threshold,
        )
        easyocr_started = time.perf_counter()
        easyocr_boxes = []
        if include_easyocr:
            easyocr_boxes = _detect_easyocr_text_lines(
                readers[page["language"]],
                page["image"],
            )
        easyocr_region_boxes = (
            _group_text_lines_by_bubble(easyocr_boxes, bubble_boxes)
            if include_easyocr
            else []
        )
        proximity_region_boxes = (
            _group_text_lines(easyocr_boxes, page["reading_mode"])
            if include_easyocr
            else []
        )
        easyocr_seconds = round(time.perf_counter() - easyocr_started, 3)
        easyocr_metrics = (
            _box_metrics(
                easyocr_boxes,
                [
                    tuple(box)
                    for region in page["regions"]
                    for box in region["text_line_boxes"]
                ],
                iou_threshold,
            )
            if include_easyocr
            else None
        )
        easyocr_region_metrics = (
            _box_metrics(
                easyocr_region_boxes,
                expected_text,
                iou_threshold,
            )
            if include_easyocr
            else None
        )
        proximity_region_metrics = (
            _box_metrics(
                proximity_region_boxes,
                expected_text,
                iou_threshold,
            )
            if include_easyocr
            else None
        )
        order_metrics = _reading_metrics(
            bubble_boxes,
            expected_bubbles,
            page["reading_mode"],
            iou_threshold,
        )
        easyocr_order_metrics = (
            _reading_metrics(
                easyocr_region_boxes,
                expected_text,
                page["reading_mode"],
                iou_threshold,
                _grouped_region_order_boxes(easyocr_region_boxes, bubble_boxes),
            )
            if include_easyocr
            else None
        )
        reading_results.append(order_metrics)
        if easyocr_order_metrics is not None:
            easyocr_reading_results.append(easyocr_order_metrics)
        proximity_order_metrics = (
            _reading_metrics(
                proximity_region_boxes,
                expected_text,
                page["reading_mode"],
                iou_threshold,
            )
            if include_easyocr
            else None
        )
        if proximity_order_metrics is not None:
            proximity_reading_results.append(proximity_order_metrics)
        page_results.append({
            "id": page["id"],
            "language": page["language"],
            "reading_mode": page["reading_mode"],
            "region_count": len(page["regions"]),
            "bubble_detection": bubble_metrics,
            "text_detection": text_metrics,
            "easyocr_text_line_detection": easyocr_metrics,
            "easyocr_text_region_detection": easyocr_region_metrics,
            "easyocr_proximity_region_detection": proximity_region_metrics,
            "easyocr_inference_seconds": easyocr_seconds if include_easyocr else None,
            "reading_order": order_metrics,
            "easyocr_reading_order": easyocr_order_metrics,
            "easyocr_proximity_reading_order": proximity_order_metrics,
            "ground_truth": page["regions"],
            "predicted_bubble_boxes": [list(box) for box in bubble_boxes],
            "predicted_text_boxes": [
                list(box) if box is not None else None
                for box in text_boxes
            ],
            "predicted_easyocr_line_boxes": [list(box) for box in easyocr_boxes],
            "predicted_easyocr_region_boxes": [
                list(box) for box in easyocr_region_boxes
            ],
            "predicted_easyocr_proximity_region_boxes": [
                list(box) for box in proximity_region_boxes
            ],
        })

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "pillow": pillow_version,
            "easyocr": version("easyocr") if include_easyocr else None,
            "device": "cpu",
        },
        "dataset": str(dataset),
        "image_directory": str(image_directory),
        "record_count": len(records),
        "page_count": len(page_results),
        "baseline": {
            "name": "synthetic-contrast-connected-components",
            "description": (
                "Connected components on high-contrast synthetic bubble fills; "
                "text boxes are dark-pixel bounds inside detected bubbles."
            ),
        },
        "text_detector": "easyocr" if include_easyocr else "pixel-baseline-only",
        "region_grouping_methods": (
            {
                "proximity": "spatial grouping of EasyOCR line boxes",
                "bubble_anchored": (
                    "union of EasyOCR line boxes assigned to high-contrast "
                    "connected-component bubble boxes"
                ),
            }
            if include_easyocr
            else None
        ),
        "initialization_seconds": initialization_seconds,
        "iou_threshold": iou_threshold,
        "scope": (
            "Synthetic pages rendered from the existing English/Japanese text set; "
            "includes left-to-right horizontal, right-to-left horizontal, and "
            "right-to-left vertical reading modes. Reading mode is supplied by the "
            "annotation, not inferred. It does not evaluate real manga, SFX, or "
            "panel-level reading order."
        ),
        "summary": {
            "bubble_detection": _aggregate_box_metrics(
                page_results,
                "predicted_bubble_boxes",
                "bbox",
                iou_threshold,
            ),
            "text_detection": _aggregate_box_metrics(
                page_results,
                "predicted_text_boxes",
                "text_bbox",
                iou_threshold,
            ),
            "easyocr_text_line_detection": (
                _aggregate_easyocr_line_metrics(page_results, iou_threshold)
                if include_easyocr
                else None
            ),
            "easyocr_text_line_detection_by_language": (
                {
                    language: _aggregate_easyocr_line_metrics(
                        [
                            page
                            for page in page_results
                            if page["language"] == language
                        ],
                        iou_threshold,
                    )
                    for language in sorted({page["language"] for page in page_results})
                }
                if include_easyocr
                else None
            ),
            "easyocr_text_region_detection": (
                _aggregate_box_metrics(
                    page_results,
                    "predicted_easyocr_region_boxes",
                    "text_bbox",
                    iou_threshold,
                )
                if include_easyocr
                else None
            ),
            "easyocr_text_region_detection_by_language": (
                {
                    language: _aggregate_box_metrics(
                        [
                            page
                            for page in page_results
                            if page["language"] == language
                        ],
                        "predicted_easyocr_region_boxes",
                        "text_bbox",
                        iou_threshold,
                    )
                    for language in sorted({page["language"] for page in page_results})
                }
                if include_easyocr
                else None
            ),
            "easyocr_proximity_region_detection": (
                _aggregate_box_metrics(
                    page_results,
                    "predicted_easyocr_proximity_region_boxes",
                    "text_bbox",
                    iou_threshold,
                )
                if include_easyocr
                else None
            ),
            "easyocr_proximity_region_detection_by_language": (
                {
                    language: _aggregate_box_metrics(
                        [
                            page
                            for page in page_results
                            if page["language"] == language
                        ],
                        "predicted_easyocr_proximity_region_boxes",
                        "text_bbox",
                        iou_threshold,
                    )
                    for language in sorted({page["language"] for page in page_results})
                }
                if include_easyocr
                else None
            ),
            "easyocr_mean_inference_seconds": (
                round(
                    sum(page["easyocr_inference_seconds"] for page in page_results)
                    / len(page_results),
                    3,
                )
                if include_easyocr and page_results
                else None
            ),
            "reading_order": _reading_order_summary(reading_results),
            "easyocr_grouped_reading_order": (
                _reading_order_summary(easyocr_reading_results)
                if include_easyocr
                else None
            ),
            "easyocr_proximity_reading_order": (
                _reading_order_summary(proximity_reading_results)
                if include_easyocr
                else None
            ),
        },
        "pages": page_results,
    }


def write_region_benchmark_report(report: dict[str, Any], output: Path) -> None:
    write_report(report, output)
