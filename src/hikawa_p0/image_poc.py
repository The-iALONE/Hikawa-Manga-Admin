import shutil
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont, features


def composite_approved_mask(
    original: Image.Image,
    processed: Image.Image,
    mask: Image.Image,
) -> Image.Image:
    if original.size != processed.size or mask.size != original.size:
        raise ValueError("original, processed, and mask images must have matching sizes")
    if original.mode != processed.mode:
        raise ValueError("original and processed images must have matching modes")
    if mask.mode != "L":
        raise ValueError("mask must use 8-bit grayscale mode")

    output = original.copy()
    output.paste(processed, (0, 0), mask)
    return output


def _render_sample(
    text: str,
    font_path: Path,
    layout_engine: ImageFont.Layout,
    use_raqm: bool,
) -> Image.Image:
    image = Image.new("RGB", (1000, 100), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(font_path), 34, layout_engine=layout_engine)
    options: dict[str, Any] = {"anchor": "rt", "fill": "black", "font": font}
    if use_raqm:
        options.update(direction="rtl", language="fa")
    draw.text((970, 16), text, **options)
    return image


def _pixel_preservation_result() -> dict[str, Any]:
    size = (24, 24)
    original = Image.new("RGB", size)
    original.putdata([
        (x * 7 % 256, y * 11 % 256, (x + y) * 5 % 256)
        for y in range(size[1])
        for x in range(size[0])
    ])
    processed = Image.new("RGB", size, (220, 40, 90))
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rectangle((6, 6, 17, 17), fill=255)
    output = composite_approved_mask(original, processed, mask)

    changed_outside = 0
    changed_inside = 0
    outside_pixels = 0
    for y in range(size[1]):
        for x in range(size[0]):
            is_approved = mask.getpixel((x, y)) > 0
            changed = output.getpixel((x, y)) != original.getpixel((x, y))
            if is_approved:
                changed_inside += int(changed)
            else:
                outside_pixels += 1
                changed_outside += int(changed)

    return {
        "outside_mask_pixels": outside_pixels,
        "changed_outside_mask_pixels": changed_outside,
        "changed_inside_mask_pixels": changed_inside,
        "passed": changed_outside == 0 and changed_inside > 0,
    }


def run_image_poc(output_path: Path, font_path: Path) -> dict[str, Any]:
    if not font_path.is_file():
        raise FileNotFoundError(f"font file not found: {font_path}")

    raqm_available = features.check_feature("raqm")
    pango_view_available = shutil.which("pango-view") is not None
    pixel_preservation = _pixel_preservation_result()
    if not raqm_available:
        return {
            "render_comparison": None,
            "font": str(font_path),
            "raqm_available": False,
            "pango_view_available": pango_view_available,
            "render_blocked_reason": (
                "This Pillow build has no libraqm support; install a RAQM-enabled "
                "build or provide Pango before comparing Persian shaping."
            ),
            "pixel_preservation": pixel_preservation,
        }

    text = "باید قبل از شدیدتر شدن باران برویم — Chapter 3"
    raqm_sample = _render_sample(
        text, font_path, ImageFont.Layout.RAQM, use_raqm=True
    )
    basic_sample = _render_sample(
        text, font_path, ImageFont.Layout.BASIC, use_raqm=False
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    comparison = Image.new("RGB", (1000, 260), "#f2f2f2")
    draw = ImageDraw.Draw(comparison)
    label_font = ImageFont.truetype(str(font_path), 22)
    draw.text((20, 12), "Pillow RAQM" if raqm_available else "Pillow basic (RAQM unavailable)",
              font=label_font, fill="black")
    comparison.paste(raqm_sample, (0, 42))
    draw.text((20, 145), "Pillow basic", font=label_font, fill="black")
    comparison.paste(basic_sample, (0, 175))
    comparison.save(output_path, format="PNG")

    return {
        "render_comparison": str(output_path),
        "font": str(font_path),
        "raqm_available": True,
        "pango_view_available": pango_view_available,
        "raqm_vs_basic_different_pixels": sum(
            1
            for raqm_pixel, basic_pixel in zip(
                raqm_sample.getdata(), basic_sample.getdata()
            )
            if raqm_pixel != basic_pixel
        ),
        "pixel_preservation": pixel_preservation,
    }
