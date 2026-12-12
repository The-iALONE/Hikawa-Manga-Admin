import json
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw


SUPPORTED_REGION_LANGUAGES = ("en", "ja")
_SCRIPT_LANGUAGES = {
    "en": "en",
    "english": "en",
    "latin": "en",
    "ja": "ja",
    "japanese": "ja",
}


class RegionAnnotationError(ValueError):
    pass


def region_language(region: dict[str, Any]) -> str | None:
    """Return the declared text language of a region, or None if unknown.

    A region uses the explicit ``language`` field first and falls back to the
    older ``script`` field, so existing annotations keep working.
    """
    language = region.get("language")
    if isinstance(language, str) and language.strip():
        return language.strip().lower()
    script = region.get("script")
    if isinstance(script, str) and script.strip():
        return _SCRIPT_LANGUAGES.get(script.strip().lower())
    return None


def validate_region_annotations(
    annotation_path: Path,
    image_root: Path,
) -> dict[str, Any]:
    try:
        annotations = json.loads(annotation_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RegionAnnotationError(
            f"could not read annotation JSON {annotation_path}: {exc}"
        ) from exc

    if not isinstance(annotations, dict) or annotations.get("schema_version") != 1:
        raise RegionAnnotationError("annotation schema_version must be 1")
    pages = annotations.get("images")
    if not isinstance(pages, list) or not pages:
        raise RegionAnnotationError("annotations must contain a non-empty images list")

    validated_pages = []
    for page_index, page in enumerate(pages):
        context = f"images[{page_index}]"
        if not isinstance(page, dict):
            raise RegionAnnotationError(f"{context} must be an object")
        image_name = page.get("image")
        if not isinstance(image_name, str) or not image_name:
            raise RegionAnnotationError(f"{context}.image must be a non-empty path")
        image_relative_path = Path(image_name)
        if image_relative_path.is_absolute() or ".." in image_relative_path.parts:
            raise RegionAnnotationError(
                f"{context}.image must stay within the image root"
            )
        image_path = image_root / image_relative_path
        try:
            with Image.open(image_path) as image:
                actual_width, actual_height = image.size
        except (OSError, ValueError) as exc:
            raise RegionAnnotationError(
                f"{context}.image could not be opened at {image_path}: {exc}"
            ) from exc

        width = page.get("width")
        height = page.get("height")
        if (
            not isinstance(width, int)
            or isinstance(width, bool)
            or not isinstance(height, int)
            or isinstance(height, bool)
            or width < 1
            or height < 1
        ):
            raise RegionAnnotationError(
                f"{context}.width and height must be positive integers"
            )
        if width != actual_width or height != actual_height:
            raise RegionAnnotationError(
                f"{context} declares {width}x{height}, but the source is "
                f"{actual_width}x{actual_height}"
            )

        item_groups = {}
        all_ids: set[str] = set()
        for key in ("bubbles", "text_regions", "special_marks"):
            items = page.get(key)
            if not isinstance(items, list):
                raise RegionAnnotationError(f"{context}.{key} must be a list")
            item_groups[key] = items
            for item_index, item in enumerate(items):
                item_context = f"{context}.{key}[{item_index}]"
                if not isinstance(item, dict):
                    raise RegionAnnotationError(f"{item_context} must be an object")
                item_id = item.get("id")
                if not isinstance(item_id, str) or not item_id:
                    raise RegionAnnotationError(f"{item_context}.id is required")
                if not isinstance(item.get("kind"), str) or not item["kind"]:
                    raise RegionAnnotationError(f"{item_context}.kind is required")
                if item_id in all_ids:
                    raise RegionAnnotationError(
                        f"{context} contains duplicate annotation id {item_id!r}"
                    )
                all_ids.add(item_id)
                _validate_box(
                    item.get("bbox"),
                    width,
                    height,
                    f"{item_context}.bbox",
                )

        bubble_ids = {item["id"] for item in item_groups["bubbles"]}
        region_ids = {item["id"] for item in item_groups["text_regions"]}
        mark_ids = {item["id"] for item in item_groups["special_marks"]}
        reading_ranks = []
        for item_index, region in enumerate(item_groups["text_regions"]):
            region_context = f"{context}.text_regions[{item_index}]"
            bubble_id = region.get("bubble_id")
            if bubble_id is not None and bubble_id not in bubble_ids:
                raise RegionAnnotationError(
                    f"{region_context}.bubble_id references unknown id {bubble_id!r}"
                )
            language = region.get("language")
            if language is not None and (
                not isinstance(language, str) or not language.strip()
            ):
                raise RegionAnnotationError(
                    f"{region_context}.language must be a non-empty string or null"
                )
            reading_rank = region.get("reading_order_index")
            if reading_rank is not None:
                if (
                    not isinstance(reading_rank, int)
                    or isinstance(reading_rank, bool)
                    or reading_rank < 1
                ):
                    raise RegionAnnotationError(
                        f"{region_context}.reading_order_index must be a positive integer or null"
                    )
                reading_ranks.append(reading_rank)
            contains_mark_ids = region.get("contains_special_mark_ids", [])
            if not isinstance(contains_mark_ids, list):
                raise RegionAnnotationError(
                    f"{region_context}.contains_special_mark_ids must be a list"
                )
            for mark_id in contains_mark_ids:
                if mark_id not in mark_ids:
                    raise RegionAnnotationError(
                        f"{region_context} references unknown special mark {mark_id!r}"
                    )

        if sorted(reading_ranks) != list(range(1, len(reading_ranks) + 1)):
            raise RegionAnnotationError(
                f"{context} reading_order_index values must be unique and contiguous from 1"
            )

        for item_index, mark in enumerate(item_groups["special_marks"]):
            mark_context = f"{context}.special_marks[{item_index}]"
            parent_id = mark.get("parent_region_id")
            if parent_id is not None and parent_id not in region_ids:
                raise RegionAnnotationError(
                    f"{mark_context}.parent_region_id references unknown id {parent_id!r}"
                )
            bubble_id = mark.get("bubble_id")
            if bubble_id is not None and bubble_id not in bubble_ids:
                raise RegionAnnotationError(
                    f"{mark_context}.bubble_id references unknown id {bubble_id!r}"
                )

        validated_pages.append({
            "image": image_name,
            "width": width,
            "height": height,
            "bubble_count": len(item_groups["bubbles"]),
            "text_region_count": len(item_groups["text_regions"]),
            "special_mark_count": len(item_groups["special_marks"]),
            "source_path": image_path,
            "page": page,
        })

    return {
        "schema_version": 1,
        "annotation_status": annotations.get("annotation_status"),
        "page_count": len(validated_pages),
        "pages": validated_pages,
    }


def _validate_box(
    box: Any,
    width: int,
    height: int,
    context: str,
) -> None:
    if (
        not isinstance(box, list)
        or len(box) != 4
        or any(not isinstance(value, int) or isinstance(value, bool) for value in box)
    ):
        raise RegionAnnotationError(f"{context} must contain four integer coordinates")
    left, top, right, bottom = box
    if not (0 <= left < right <= width and 0 <= top < bottom <= height):
        raise RegionAnnotationError(
            f"{context} must be a non-empty box within {width}x{height}"
        )


def render_region_annotation_previews(
    annotation_path: Path,
    image_root: Path,
    output_directory: Path,
) -> dict[str, Any]:
    validation = validate_region_annotations(annotation_path, image_root)
    output_paths = []
    for validated_page in validation["pages"]:
        page = validated_page["page"]
        with Image.open(validated_page["source_path"]) as source:
            image = source.convert("RGB")

        header_height = 34
        canvas = Image.new("RGB", (image.width, image.height + header_height), "white")
        canvas.paste(image, (0, header_height))
        draw = ImageDraw.Draw(canvas)
        draw.text(
            (8, 8),
            "Reviewed labels: text=green, enclosure=blue, SFX=orange, mark=magenta",
            fill="black",
        )
        for enclosure in page["bubbles"]:
            _draw_box(draw, enclosure["bbox"], header_height, (0, 100, 255), 4)
        for region in page["text_regions"]:
            color = (255, 140, 0) if region["kind"] == "sound_effect" else (0, 200, 0)
            _draw_box(draw, region["bbox"], header_height, color, 3)
        for mark in page["special_marks"]:
            _draw_box(draw, mark["bbox"], header_height, (220, 0, 200), 4)

        relative_path = Path(validated_page["image"])
        output_path = output_directory / relative_path.parent / f"{relative_path.stem}-annotated.jpg"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(output_path, quality=94)
        output_paths.append(str(output_path))

    return {
        "valid": True,
        "annotation_status": validation["annotation_status"],
        "page_count": validation["page_count"],
        "previews": output_paths,
    }


def _draw_box(
    draw: ImageDraw.ImageDraw,
    box: list[int],
    vertical_offset: int,
    color: tuple[int, int, int],
    width: int,
) -> None:
    left, top, right, bottom = box
    draw.rectangle(
        (left, top + vertical_offset, right, bottom + vertical_offset),
        outline=color,
        width=width,
    )
