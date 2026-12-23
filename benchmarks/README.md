# Phase 0 Benchmarks

این پوشه benchmark harness اولیه‌ی فاز صفر است. دیتاست فعلی synthetic و permission-safe است و هیچ دیتای واقعی با copyright ندارد.

## Setup

```powershell
cd "f:\i ALONE\Projects\Hikawa-Manga-Admin"
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -e .
```

For the selected OCR POC on Windows, install CPU-only PyTorch first (the GTX 1650 has limited VRAM and is used by local Qwen), then the optional engines:

```powershell
.venv\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\python.exe -m pip install -e ".[ocr]"
```

EasyOCR downloads language models on first initialization; Manga OCR downloads an approximately 400 MB model on first use.
The OCR POC uses CPU-only inference and synthetic English/Japanese speech-bubble crops. With `--limit-per-language 40`, it renders 275 samples (40 English and 15 Japanese base texts across five variants: clean, small-font, low-contrast, rotated, and blurred). English is intentionally the larger benchmark, while Japanese remains in scope. This is still a synthetic POC, not a representative manga OCR score. On this Windows machine, set `HF_HUB_DISABLE_XET=1` before the command because Application Control blocks the optional `hf_xet` DLL; the standard Hub downloader works.

Latest baseline run: EasyOCR English achieved 58/200 exact matches (mean CER 0.0505, WER 0.2214); EasyOCR Japanese achieved 40/75 (CER 0.0838); Manga OCR Japanese achieved 8/75 (CER 0.4169). The expanded text includes punctuation, numbers, contractions, and ellipses; scores on the original 20 English and 3 Japanese base texts were unchanged.

The selected packages are [EasyOCR 1.7.2](https://pypi.org/project/easyocr/1.7.2/) and [Manga OCR 0.1.16](https://pypi.org/project/manga-ocr/0.1.16/). Both projects report Apache-2.0; verify model-weight terms separately before production use.

## Comparing OCR engines

The comparison harness can run EasyOCR and PaddleOCR for English and Japanese, docTR for English, and Manga OCR for Japanese. The newly added engines are optional and pinned to the versions below. Use a separate environment so their framework dependencies cannot disturb the existing Qwen/OCR environment:

```powershell
py -3.12 -m venv .venv-ocr-compare
.\.venv-ocr-compare\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.\.venv-ocr-compare\Scripts\python.exe -m pip install -e ".[ocr,ocr-paddle,ocr-doctr]"
```

Pinned comparison packages: PaddleOCR 3.8.0 with PaddlePaddle CPU 3.2.0, and docTR 1.2.0. PaddleOCR's current pipeline includes English and Japanese; docTR is only scored for English in this benchmark. First use may download model weights. On this Windows machine, set `HF_HUB_DISABLE_XET=1` before running if model downloads are blocked by Application Control.

On the current Windows host, PaddleOCR 3.8.0 import is blocked when `pandas._libs.testing` loads by Windows Application Control; do not disable or work around the policy. docTR 1.2.0 initially hit a similar `h5py.h5f` load denial, but a subsequent run succeeded. The full comparison includes docTR; PaddleOCR remains unavailable unless an approved runtime/package route is provided.

On the same 200 synthetic English crops, docTR achieved 170/200 exact matches (CER 0.0587, WER 0.0939; 1.192 s/crop), while EasyOCR achieved 58/200 (CER 0.0505, WER 0.2214; 0.810 s/crop). docTR was stronger on exact match and WER, but its rotated-variant CER was 0.2547. On Japanese, EasyOCR scored 40/75 and Manga OCR 8/75; docTR was not evaluated. See [the standalone results note](OCR_BENCHMARK_RESULTS.md) and raw [engine comparison report](../reports/ocr-engine-comparison.json).

Run the same synthetic benchmark set through the selected engines:

```powershell
$env:HF_HUB_DISABLE_XET='1'
.\.venv-ocr-compare\Scripts\hikawa-p0.exe ocr-compare `
  --engines easyocr doctr manga-ocr `
  --limit-per-language 40 `
  --output reports\ocr-engine-comparison.json
```

The report contains per-crop predictions, exact matches, CER/WER where applicable, confidence when exposed by an engine, and inference time. The two pages in `Manga-test-dep` are test-only qualitative inputs: they are not read by this command, added to the synthetic dataset, or included in benchmark reports.

PaddleOCR remains available as an explicit `--engines paddleocr` option for environments where its dependencies are approved and executable. It is not in the default engine list on this Windows host because Application Control currently blocks a required pandas DLL.

## Page-region and reading-order benchmark

`region-benchmark` turns the existing 55 English/Japanese text samples into 10 synthetic multi-region pages. It measures bubble-box and text-box precision/recall/F1 at IoU 0.5, false merges, and exact page reading order. Reading layouts cover English left-to-right, Japanese right-to-left horizontal, and Japanese vertical right-to-left. The annotated reading mode is supplied to the order evaluator; automatic writing-direction classification is not measured.

The default color-connected-components baseline is a harness sanity check, not a manga detector. To also run EasyOCR's full-page text detector (without OCR recognition), first install the `ocr` extra and run:

```powershell
.\.venv\Scripts\hikawa-p0.exe region-benchmark `
  --limit-per-language 40 `
  --easyocr `
  --output reports\region-benchmark.json
```

Current synthetic result: the high-contrast pixel baseline matched 55/55 bubble boxes and text blocks. Raw EasyOCR line detection matched 89/111 annotated lines (precision 0.7008, recall 0.8018, F1 0.7479); English F1 was 0.8827 and Japanese F1 0.3390. Grouping EasyOCR lines by spatial proximity yielded 54/55 text regions (precision 0.9643, recall 0.9818, F1 0.9730); English reached 40/40 and Japanese 14/15 (F1 0.9032). Its reading order was exact on 2/10 pages (mean pairwise accuracy 0.78). Grouping lines using high-contrast connected-component bubble boxes yielded 54/55 regions (F1 0.9818), with 9/10 exact reading-order pages and 1.0 pairwise accuracy. The latter is a bubble-anchored upper-bound comparison, not a standalone manga bubble detector. The annotated reading mode is supplied to both order evaluators. Mean EasyOCR detection time was 2.611 seconds per page on CPU in this run, excluding model initialization.

These results are synthetic-only: bubble fills and outlines are deliberately separable, the bubble-anchored grouping exploits those components, the reading mode is known, and SFX, panel segmentation, overlaps, effects, and real manga are not covered. The two pages in `Manga-test-dep` were checked separately for qualitative visualization only; they have no ground truth and are excluded from this formal dataset and score. Comic Text Detector was not run: its [repository identifies GPL-3.0](https://github.com/dmMaze/comic-text-detector), and its separately distributed pretrained checkpoint needs its own license/provenance review before adoption. See the raw [region benchmark report](../reports/region-benchmark.json) and generated previews under `reports/region-benchmark/images/`.

### Preparing manually annotated pages

Use the `review-region-annotations` command to validate a version-1 JSON annotation file against its source images and render review overlays. It checks image dimensions, in-bounds `xyxy` boxes, unique IDs, annotation references, and contiguous reading-order ranks. It does not infer annotations or claim detector accuracy.

```powershell
.\.venv\Scripts\hikawa-p0.exe review-region-annotations `
  --annotations path\to\annotations.json `
  --image-root path\to\image-root `
  --output-directory reports\region-annotation-previews
```

Keep source pages local unless they are approved for repository inclusion. `Manga-test-dep` remains qualitative-only; its provisional labels are not blind ground truth and must not be used as a formal score. For a meaningful manual evaluation set, annotate a separate set of pages before viewing detector overlays, then run the detectors and compare their outputs to those fixed annotations.

## Commands

```powershell
.venv\Scripts\hikawa-p0 environment
.venv\Scripts\hikawa-p0 validate-dataset
.venv\Scripts\hikawa-p0 cost --input 2 --output 10
.venv\Scripts\hikawa-p0 image-poc --output reports\persian-render-poc.png
$env:HF_HUB_DISABLE_XET='1'
.venv\Scripts\hikawa-p0 ocr-poc --limit-per-language 40
.venv-ocr-compare\Scripts\hikawa-p0.exe ocr-compare --limit-per-language 40
.\.venv\Scripts\hikawa-p0.exe region-benchmark --limit-per-language 40 --easyocr
.\.venv\Scripts\hikawa-p0.exe review-region-annotations --annotations path\to\annotations.json --image-root path\to\image-root
.venv\Scripts\hikawa-p0 smoke --base-url http://127.0.0.1:8080/v1 --model qwen3.6 --output reports/translation-benchmarks/qwen-smoke.json
.venv\Scripts\hikawa-p0 benchmark --base-url http://127.0.0.1:8080/v1 --model qwen3.6 --limit 5 --strategy both
```

## Run the verified Qwen GGUF with llama.cpp

The model file is expected at:

```text
C:\Users\i ALONE\Downloads\Qwen3.6-35B-A3B-UD-Q2_K_XL.gguf
```

The harness owner installs the official Windows CUDA 12.4 llama.cpp release under `D:\Hikawa-P0\llama.cpp`. Once `llama-server.exe` is present, start an initial conservative local server:

```powershell
D:\Hikawa-P0\llama.cpp\llama-server.exe `
  -m "C:\Users\i ALONE\Downloads\Qwen3.6-35B-A3B-UD-Q2_K_XL.gguf" `
  -ngl 0 -c 4096 -fa on -np 1 `
  --spec-type draft-mtp --spec-draft-n-max 2 `
  --reasoning off --no-reasoning-preserve -n 1024 `
  --host 127.0.0.1 --port 8080
```

Use `-ngl 0` for the CPU/MTP baseline on this 4GB GTX 1650. Explicitly offloading 5 layers to CUDA0 was much slower on this machine (0.61 prompt tokens/s), so GPU layer tuning should be a separate experiment. The harness binds to loopback; do not expose this model server to a public network.
Smoke requests default to `max_tokens=384`; benchmark requests default to `max_tokens=1024` because the one-call strategy returns three candidates. The server's `-n 1024` is a second guard against unbounded generation.

After the server reports ready, open another PowerShell and run:

```powershell
.venv\Scripts\hikawa-p0 benchmark `
  --base-url http://127.0.0.1:8080/v1 `
  --model Qwen3.6-35B-A3B-UD-Q2_K_XL `
  --max-tokens 1024 `
  --limit 5 `
  --strategy both `
  --output reports/translation-benchmarks/qwen-local-benchmark.json
```

The benchmark runs the same dialogue set using one structured call and three individual calls, validates the outputs, records latency/provider token usage and writes per-example responses. Human quality scoring remains a separate step; the reference translations are not sent to the model.

`image-poc` checks exact preservation outside a synthetic approved mask and renders a Persian RAQM-vs-basic comparison when the installed Pillow build supports libraqm. On Windows builds without libraqm, it reports the rendering blocker without producing a misleading image. The Pango comparison cannot run on this Windows host (see below); it ran in WSL instead.

### Enable RAQM (FriBiDi) on Windows

Official Pillow wheels include libraqm, but load `fribidi.dll` at runtime. Without it `features.check("raqm")` is `False`. The verified fix on this host:

1. Download `mingw-w64-x86_64-fribidi` from the MSYS2 mingw64 repository (verified: 1.0.18-1).
2. Extract `mingw64/bin/libfribidi-0.dll` from the `.pkg.tar.zst` (Windows `bsdtar` reads zstd).
3. Copy it to `.venv\Scripts\` and also name a copy `fribidi.dll` in the same folder.
4. Add that folder to `PATH` for the run, because Windows does not search the script folder for `LoadLibrary`:

```bash
PATH="$PWD/.venv/Scripts:$PATH" .venv/Scripts/hikawa-p0.exe image-poc --output reports/persian-render-poc.png
```

Verified result on 2026-12-12: `raqm_available: true`, `raqm_vs_basic_different_pixels: 9015`, pixel preservation passed, exit code 0. The RAQM sample joins Persian letters in correct RTL order; the basic sample shows disconnected, reversed letters.

### Persian bubble fit (RAQM)

`hikawa-p0 bubble-fit` measures how Persian dialogue fits annotated speech-bubble boxes. For each text and box it tries the largest font size down to the smallest, wraps on spaces with measured widths, and reports the chosen size, line count and overflow ratio. Boxes come from `reports/manga-test-dep-region-annotations.json`; texts come from `reference_persian` in `benchmarks/data/dialogues.jsonl`.

```bash
PATH="$PWD/.venv/Scripts:$PATH" .venv/Scripts/hikawa-p0.exe bubble-fit --output reports/bubble-fit.json
```

Options: `--max-font-size` (default 64), `--min-font-size` (8), `--padding` (6), `--readable-font-size` (18), `--limit`, `--font`, `--annotations`, `--dataset`. Font sizes are absolute pixels on the source page.

Measured on 2026-12-12 (RAQM, Tahoma, 15 dataset texts × 10 annotated bubbles = 150 pairs): all 150 pairs fit, the smallest chosen size was 21 px, the median 45.5 px, 46 pairs hit the 64 px cap, and no pair fell below the 18 px readable size. This is a synthetic pairing: every dataset sentence is tested in every bubble, so it is not a real page layout result. Bubble outlines are treated as rectangles, so the round bubble shape is ignored.

### Cleaning benchmark (OpenCV vs LaMa)

`cleaning-benchmark` builds a mask from the annotated text regions, runs Telea, Navier-Stokes and LaMa inpainting, and reports how many pixels changed outside the mask, how much text tone disappeared inside it, and the time per page. Outputs: `reports/cleaning-benchmark.json` and one preview strip per method and page in `reports/cleaning-benchmark/`.

LaMa needs its own environment, because `simple-lama-inpainting` pins numpy < 2 and would downgrade numpy and Pillow for the main venv:

```bash
python -m venv .venv-lama
.venv-lama/Scripts/python -m pip install simple-lama-inpainting
```

```bash
PATH="$PWD/.venv/Scripts:$PATH" .venv/Scripts/hikawa-p0.exe cleaning-benchmark
```

The command finds `.venv-lama` by itself; `--lama-python` overrides it, and a missing LaMa environment is reported as unavailable instead of failing the run. On Linux use `.venv-lama/bin/python`.

Measured on 2026-12-12 on the two annotated pages (14 text regions, masks of 346,827 and 256,219 pixels, margin 3 px, `cv2.inpaint` radius 3): all three methods changed **0 pixels outside the mask**, both in their raw output and after compositing only the masked area back onto the page. Text removal ratio (the larger of the dark-pixel drop and the light-pixel drop): page 1, dark text — Telea 0.991, NS 0.989, LaMa 0.994; page 2, white text on a black panel — Telea 0.479, NS 0.607, LaMa 0.740. Time per page: Telea 0.32 s, NS 0.28 s, LaMa 30.5 s and 34.3 s on CPU.

Visual check of the previews: both OpenCV methods leave blurred smears where the letters were. LaMa fills cleanly on the flat bubble and the black panel, but on page 2 one text region sits on a character face (the SFX region); LaMa repainted that area as flat black and erased the drawing. The mask is the text box plus 3 px, so any method loses artwork when the text lies on top of the art. A mask limited to the glyph pixels, and a bounded LaMa patch, are needed before either method can be called production-ready.

### Pango is blocked on this host

Pango 1.59.0 was extracted from the MSYS2 mingw64 packages (27-package dependency closure) into an external tools folder, and `pango-view.exe` is present. It cannot run: Windows returns `WinError 4551` (`An Application Control policy has blocked this file`) when loading `libpango-1.0-0.dll` and `libpangocairo-1.0-0.dll`. The GTK3 runtime installer is blocked the same way. The blocker is Smart App Control (`HKLM\SYSTEM\CurrentControlSet\Control\CI\Policy` → `VerifiedAndReputablePolicyState = 1`), which has no per-file allowlist. Do not disable it: turning it off cannot be undone without reinstalling Windows. Cairo, HarfBuzz, FreeType and fontconfig DLLs do load.

### Run the Pango comparison on Linux

Pango is native on Linux, so the comparison runs there (WSL, a Linux VM, or a Linux CI runner). `benchmarks/pango_compare.py` renders the same sample text with `pango-view` and with Pillow/RAQM, then reports ink-box sizes and an aligned pixel-difference ratio.

```bash
sudo apt-get install -y pango1.0-tools libpango1.0-dev libraqm0 fonts-vazirmatn
bash benchmarks/pango_compare.sh
```

The script needs a font with Arabic glyphs (`--font` overrides the default Vazirmatn/Noto lookup). It writes `reports/pango-persian.png`, `reports/raqm-persian.png`, `reports/pango-vs-raqm.png`, and with the wrapper `reports/pango-vs-raqm.json`. Exit codes: `2` = `pango-view` missing, `3` = font missing, `4` = Pillow has no RAQM.

Measured on 2026-12-12 in WSL Ubuntu 26.04 (pango-view 1.57.0, Pillow 13.0.0 with RAQM, `Vazirmatn-Regular.ttf`, 34 px sample text, `--rtl` passed): Pango ink box 659×36 px, RAQM ink box 655×36 px, `aligned_diff_ratio` 0.1985. Both renderings shape the Persian letters joined and in the correct RTL order, and the ink heights match exactly. The width differs by 4 px (0.6 %), which points to glyph advances, not to different shaping. The 0.198 ratio is a per-pixel comparison after scaling both ink boxes to 200 px height, so anti-aliasing and hinting differences also count. Do not read it as a shaping error.

Cloud-compatible endpoints can use `--api-key-env`; API keys are read from environment variables, never stored in frontend or source.
