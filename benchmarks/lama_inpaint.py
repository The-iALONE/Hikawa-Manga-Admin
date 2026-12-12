"""Run LaMa inpainting on one image and mask, from an isolated interpreter.

`simple-lama-inpainting` pins numpy < 2, so it cannot live in the main project
venv. The cleaning benchmark therefore calls this script through a separate
interpreter (`--lama-python`).

    python benchmarks/lama_inpaint.py --image page.jpg --mask mask.png --output out.png

The mask is a grayscale PNG: white marks pixels to repaint. Exit codes:
0 done, 2 the LaMa package is missing, 3 an input file is missing.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--mask", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    try:
        from PIL import Image
        from simple_lama_inpainting import SimpleLama
    except ImportError as exc:
        print(f"LaMa is not importable in this interpreter: {exc}", file=sys.stderr)
        return 2

    for path in (args.image, args.mask):
        if not path.is_file():
            print(f"input file not found: {path}", file=sys.stderr)
            return 3

    image = Image.open(args.image).convert("RGB")
    mask = Image.open(args.mask).convert("L")
    if mask.size != image.size:
        mask = mask.resize(image.size, Image.Resampling.NEAREST)

    started = time.perf_counter()
    model = SimpleLama()
    result = model(image, mask)
    # SimpleLama pads the page up to a multiple of 8; drop the padding.
    result = result.crop((0, 0, image.width, image.height))
    elapsed = time.perf_counter() - started

    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.save(args.output, format="PNG")
    print(json.dumps({"output": str(args.output), "seconds": round(elapsed, 3)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
