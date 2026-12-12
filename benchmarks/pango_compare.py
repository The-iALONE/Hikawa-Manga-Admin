"""Compare Pango and Pillow/RAQM Persian shaping on Linux.

Pango cannot load on the Windows host (Smart App Control, WinError 4551), so the
comparison runs where Pango is native. This script renders the same sample text
with `pango-view` and with Pillow using RAQM, then reports ink-box metrics and an
aligned pixel-difference ratio.

Usage:
    python benchmarks/pango_compare.py --font /usr/share/fonts/truetype/vazirmatn/Vazirmatn-Regular.ttf

Exit codes: 0 comparison done, 2 pango-view missing, 3 font missing, 4 RAQM missing.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, features

DEFAULT_TEXT = "باید قبل از شدیدتر شدن باران برویم — Chapter 3"
DEFAULT_FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/vazirmatn/Vazirmatn-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
    "/usr/share/fonts/opentype/noto/NotoNaskhArabic-Regular.ttf",
)
# 34 px at 96 dpi is about 25.5 pt; Pango takes point sizes.
PX_TO_PT = 0.75


def _ink_bbox(image: Image.Image) -> tuple[int, int, int, int] | None:
    """Return the bounding box of non-white pixels, or None for a blank image."""
    grayscale = image.convert("L")
    mask = grayscale.point(lambda value: 255 if value < 250 else 0)
    return mask.getbbox()


def _render_pango(
    text: str,
    font_path: Path,
    font_family: str,
    size_px: int,
    output_path: Path,
) -> dict[str, object]:
    if shutil.which("pango-view") is None:
        print(
            "pango-view not found. Install it, for example on Debian/Ubuntu:\n"
            "  sudo apt-get install -y pango1.0-tools libpango1.0-dev",
            file=sys.stderr,
        )
        raise SystemExit(2)

    help_text = subprocess.run(
        ["pango-view", "--help"], capture_output=True, text=True
    ).stdout
    command = [
        "pango-view",
        "--no-display",
        "--output",
        str(output_path),
        "--text",
        text,
        "--font",
        f"{font_family} {round(size_px * PX_TO_PT, 2)}",
        "--foreground",
        "black",
        "--background",
        "white",
        "--margin",
        "20",
    ]
    if re.search(r"--rtl\b", help_text):
        command.append("--rtl")

    completed = subprocess.run(command, capture_output=True, text=True)
    if completed.returncode != 0:
        raise SystemExit(
            f"pango-view failed with exit {completed.returncode}:\n{completed.stderr}"
        )
    return {"command": command, "stderr": completed.stderr.strip()}


def _render_raqm(text: str, font_path: Path, size_px: int) -> Image.Image:
    image = Image.new("RGB", (1400, 220), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(
        str(font_path), size_px, layout_engine=ImageFont.Layout.RAQM
    )
    draw.text(
        (1380, 40),
        text,
        anchor="rt",
        fill="black",
        font=font,
        direction="rtl",
        language="fa",
    )
    return image


def _aligned_diff(left: Image.Image, right: Image.Image) -> float | None:
    """Scale both ink boxes to the same height, then count differing pixels."""
    left_box = _ink_bbox(left)
    right_box = _ink_bbox(right)
    if left_box is None or right_box is None:
        return None

    left_ink = left.crop(left_box).convert("L")
    right_ink = right.crop(right_box).convert("L")
    height = 200
    left_scaled = left_ink.resize(
        (max(1, round(left_ink.width * height / left_ink.height)), height),
        Image.Resampling.BILINEAR,
    )
    right_scaled = right_ink.resize(
        (max(1, round(right_ink.width * height / right_ink.height)), height),
        Image.Resampling.BILINEAR,
    )
    width = max(left_scaled.width, right_scaled.width)
    canvas_left = Image.new("L", (width, height), 255)
    canvas_right = Image.new("L", (width, height), 255)
    canvas_left.paste(left_scaled, (0, 0))
    canvas_right.paste(right_scaled, (0, 0))

    left_data = canvas_left.tobytes()
    right_data = canvas_right.tobytes()
    differing = sum(
        1
        for left_value, right_value in zip(left_data, right_data)
        if abs(left_value - right_value) > 48
    )
    return differing / len(left_data)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, default=None, help="TTF/OTF font file")
    parser.add_argument(
        "--font-family", default=None, help="family name for Pango; default from file"
    )
    parser.add_argument("--text", default=DEFAULT_TEXT, help="sample text")
    parser.add_argument("--size-px", type=int, default=34, help="font size in pixels")
    parser.add_argument(
        "--output-dir", type=Path, default=Path("reports"), help="where PNGs go"
    )
    parser.add_argument("--json-out", type=Path, default=None, help="write JSON here")
    args = parser.parse_args()

    if not features.check_feature("raqm"):
        print(
            "This Pillow build has no RAQM support; install libraqm "
            "(for example `apt-get install -y libraqm0`).",
            file=sys.stderr,
        )
        return 4

    font_path = args.font
    if font_path is None:
        for candidate in DEFAULT_FONT_CANDIDATES:
            if Path(candidate).is_file():
                font_path = Path(candidate)
                break
    if font_path is None or not font_path.is_file():
        print(
            "No Persian-capable font found. Pass --font, or install one, "
            "for example `apt-get install -y fonts-vazirmatn`.",
            file=sys.stderr,
        )
        return 3

    font_family = args.font_family or font_path.stem.split("-")[0]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    pango_path = args.output_dir / "pango-persian.png"
    raqm_path = args.output_dir / "raqm-persian.png"
    comparison_path = args.output_dir / "pango-vs-raqm.png"

    pango_info = _render_pango(
        args.text, font_path, font_family, args.size_px, pango_path
    )
    pango_image = Image.open(pango_path)
    raqm_image = _render_raqm(args.text, font_path, args.size_px)
    raqm_image.save(raqm_path)

    pango_box = _ink_bbox(pango_image)
    raqm_box = _ink_bbox(raqm_image)

    comparison = Image.new("RGB", (1400, 480), "#f2f2f2")
    draw = ImageDraw.Draw(comparison)
    label_font = ImageFont.truetype(str(font_path), 22)
    draw.text((20, 12), "Pango (pango-view)", font=label_font, fill="black")
    comparison.paste(pango_image.crop(pango_box) if pango_box else pango_image, (20, 44))
    draw.text((20, 260), "Pillow RAQM", font=label_font, fill="black")
    comparison.paste(raqm_image.crop(raqm_box) if raqm_box else raqm_image, (20, 292))
    comparison.save(comparison_path)

    result = {
        "font": str(font_path),
        "font_family": font_family,
        "size_px": args.size_px,
        "text": args.text,
        "raqm_available": True,
        "pango_output": str(pango_path),
        "raqm_output": str(raqm_path),
        "comparison_output": str(comparison_path),
        "pango_ink_bbox": pango_box,
        "raqm_ink_bbox": raqm_box,
        "pango_ink_size": [pango_box[2] - pango_box[0], pango_box[3] - pango_box[1]]
        if pango_box
        else None,
        "raqm_ink_size": [raqm_box[2] - raqm_box[0], raqm_box[3] - raqm_box[1]]
        if raqm_box
        else None,
        "aligned_diff_ratio": _aligned_diff(pango_image, raqm_image),
        "pango_command": pango_info["command"],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
