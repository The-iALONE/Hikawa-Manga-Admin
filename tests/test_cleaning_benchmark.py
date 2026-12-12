import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from hikawa_p0.cleaning_benchmark import (
    CleaningBenchmarkError,
    InpaintingUnavailableError,
    build_mask,
    evaluate_result,
    load_cleaning_pages,
    run_cleaning_benchmark,
    run_lama,
    run_opencv_inpaint,
)
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ANNOTATIONS = PROJECT_ROOT / "reports" / "manga-test-dep-region-annotations.json"
LAMA_SCRIPT = PROJECT_ROOT / "benchmarks" / "lama_inpaint.py"


def make_page(directory: Path) -> tuple[Path, Path]:
    """Write one small page with a dark text block and its annotation."""
    image = Image.new("RGB", (200, 160), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((30, 40, 90, 60), fill="black")
    image_path = directory / "page.png"
    image.save(image_path)

    annotations = {
        "schema_version": 1,
        "annotation_status": "reviewed",
        "images": [{
            "image": "page.png",
            "width": 200,
            "height": 160,
            "bubbles": [],
            "text_regions": [{
                "id": "r1",
                "bbox": [30, 40, 90, 60],
                "kind": "dialogue",
                "panel_index": 1,
                "reading_order_index": 1,
                "bubble_id": None,
            }],
            "special_marks": [],
        }],
    }
    annotation_path = directory / "annotations.json"
    annotation_path.write_text(json.dumps(annotations), encoding="utf-8")
    return annotation_path, directory


class MaskTests(unittest.TestCase):
    def test_mask_covers_box_and_margin(self) -> None:
        mask = build_mask(100, 80, [[20, 20, 40, 40]], margin=2)

        self.assertEqual(mask.shape, (80, 100))
        self.assertEqual(mask[30, 30], 255)
        self.assertEqual(mask[18, 18], 255)
        self.assertEqual(mask[10, 10], 0)

    def test_mask_clips_at_page_edge(self) -> None:
        mask = build_mask(50, 50, [[0, 0, 10, 10]], margin=5)

        self.assertEqual(mask[0, 0], 255)
        self.assertEqual(mask.shape, (50, 50))

    def test_rejects_negative_margin(self) -> None:
        with self.assertRaises(CleaningBenchmarkError):
            build_mask(10, 10, [[0, 0, 5, 5]], margin=-1)


class EvaluateResultTests(unittest.TestCase):
    def test_identity_result_changes_nothing(self) -> None:
        original = np.full((20, 20, 3), 255, dtype=np.uint8)
        mask = build_mask(20, 20, [[5, 5, 10, 10]], margin=0)

        metrics = evaluate_result(original, original.copy(), mask)

        self.assertEqual(metrics["raw_changed_outside_mask_pixels"], 0)
        self.assertEqual(metrics["composited_changed_outside_mask_pixels"], 0)
        self.assertEqual(metrics["dark_fraction_before"], 0.0)
        self.assertEqual(metrics["text_removal_ratio"], 0.0)

    def test_changes_outside_mask_are_counted_then_dropped(self) -> None:
        original = np.full((20, 20, 3), 255, dtype=np.uint8)
        mask = build_mask(20, 20, [[5, 5, 10, 10]], margin=0)
        processed = original.copy()
        processed[0:2, 0:2] = 0
        processed[6, 6] = 0

        metrics = evaluate_result(original, processed, mask)

        self.assertEqual(metrics["raw_changed_outside_mask_pixels"], 4)
        self.assertEqual(metrics["composited_changed_outside_mask_pixels"], 0)

    def test_dark_text_removal_is_measured(self) -> None:
        original = np.full((20, 20, 3), 255, dtype=np.uint8)
        original[5:10, 5:10] = 0
        mask = build_mask(20, 20, [[5, 5, 10, 10]], margin=0)
        processed = original.copy()
        processed[5:10, 5:10] = 255

        metrics = evaluate_result(original, processed, mask)

        self.assertEqual(metrics["dark_fraction_before"], 1.0)
        self.assertEqual(metrics["dark_fraction_after"], 0.0)
        self.assertEqual(metrics["removed_ink_ratio"], 1.0)
        self.assertEqual(metrics["text_removal_ratio"], 1.0)

    def test_white_text_on_black_panel_is_measured(self) -> None:
        original = np.zeros((20, 20, 3), dtype=np.uint8)
        original[5:10, 5:10] = 255
        mask = build_mask(20, 20, [[5, 5, 10, 10]], margin=0)
        processed = np.zeros((20, 20, 3), dtype=np.uint8)

        metrics = evaluate_result(original, processed, mask)

        self.assertAlmostEqual(metrics["light_fraction_before"], 1.0)
        self.assertEqual(metrics["light_fraction_after"], 0.0)
        self.assertEqual(metrics["removed_light_ratio"], 1.0)
        self.assertEqual(metrics["text_removal_ratio"], 1.0)


class OpenCvTests(unittest.TestCase):
    def test_telea_repaints_mask_and_keeps_outside(self) -> None:
        original = np.full((60, 60, 3), 255, dtype=np.uint8)
        original[20:30, 20:30] = 0
        mask = build_mask(60, 60, [[20, 20, 30, 30]], margin=1)

        filled = run_opencv_inpaint(original, mask, "opencv-telea", radius=3)
        metrics = evaluate_result(original, filled, mask)

        self.assertEqual(filled.shape, original.shape)
        self.assertEqual(metrics["composited_changed_outside_mask_pixels"], 0)
        self.assertGreater(metrics["removed_ink_ratio"] or 0.0, 0.9)

    def test_rejects_unknown_method(self) -> None:
        original = np.full((10, 10, 3), 255, dtype=np.uint8)
        mask = build_mask(10, 10, [[2, 2, 4, 4]])

        with self.assertRaises(CleaningBenchmarkError):
            run_opencv_inpaint(original, mask, "opencv-unknown")


def make_mixed_language_page(directory: Path) -> tuple[Path, Path]:
    """Write a page with English dialogue and a Japanese sound effect."""
    image = Image.new("RGB", (200, 160), "white")
    image_path = directory / "page.png"
    image.save(image_path)

    annotations = {
        "schema_version": 1,
        "annotation_status": "reviewed",
        "images": [{
            "image": "page.png",
            "width": 200,
            "height": 160,
            "bubbles": [],
            "text_regions": [
                {
                    "id": "english-line",
                    "bbox": [30, 40, 90, 60],
                    "kind": "dialogue",
                    "language": "en",
                    "bubble_id": None,
                },
                {
                    "id": "japanese-sfx",
                    "bbox": [110, 100, 160, 140],
                    "kind": "sound_effect",
                    "language": "ja",
                    "bubble_id": None,
                },
            ],
            "special_marks": [],
        }],
    }
    annotation_path = directory / "annotations.json"
    annotation_path.write_text(json.dumps(annotations), encoding="utf-8")
    return annotation_path, directory


class LoaderTests(unittest.TestCase):
    def test_loads_text_region_boxes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            annotation_path, root = make_page(Path(directory))

            pages = load_cleaning_pages(annotation_path, root)

        self.assertEqual(len(pages), 1)
        self.assertEqual(pages[0]["boxes"], [[30, 40, 90, 60]])

    def test_english_input_skips_japanese_sound_effect(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            annotation_path, root = make_mixed_language_page(Path(directory))

            pages = load_cleaning_pages(
                annotation_path, root, input_languages=["en"]
            )

        self.assertEqual(pages[0]["boxes"], [[30, 40, 90, 60]])
        self.assertEqual(pages[0]["region_ids"], ["english-line"])
        self.assertEqual(
            [region["id"] for region in pages[0]["skipped_regions"]],
            ["japanese-sfx"],
        )
        self.assertEqual(
            pages[0]["skipped_regions"][0]["reason"],
            "language_not_selected",
        )

    def test_untagged_region_is_skipped_not_guessed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            annotation_path, root = make_page(Path(directory))

            with self.assertRaises(CleaningBenchmarkError):
                load_cleaning_pages(annotation_path, root, input_languages=["en"])

    def test_without_language_filter_every_region_is_used(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            annotation_path, root = make_mixed_language_page(Path(directory))

            pages = load_cleaning_pages(annotation_path, root)

        self.assertEqual(len(pages[0]["boxes"]), 2)

    def test_rejects_missing_annotation_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(Exception):
                load_cleaning_pages(root / "missing.json", root)


class LaMaUnavailableTests(unittest.TestCase):
    def test_missing_interpreter_raises(self) -> None:
        mask = build_mask(20, 20, [[2, 2, 6, 6]])

        with self.assertRaises(InpaintingUnavailableError):
            run_lama(
                Path("page.png"),
                mask,
                Path(tempfile.gettempdir()) / "hikawa-lama-test",
                None,
                LAMA_SCRIPT,
            )

    def test_report_marks_lama_unavailable(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            annotation_path, image_root = make_page(root)
            pages = load_cleaning_pages(annotation_path, image_root)

            report = run_cleaning_benchmark(
                pages,
                ["lama"],
                root / "previews",
                None,
                LAMA_SCRIPT,
            )

        self.assertIn("lama", report["unavailable"])
        self.assertEqual(report["methods"], {})


class BenchmarkRunTests(unittest.TestCase):
    def test_opencv_report_has_summary_and_preview(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            annotation_path, image_root = make_page(root)
            pages = load_cleaning_pages(annotation_path, image_root)

            report = run_cleaning_benchmark(
                pages,
                ["opencv-telea"],
                root / "previews",
                None,
                LAMA_SCRIPT,
            )
            preview_exists = Path(
                report["methods"]["opencv-telea"]["pages"][0]["preview"]
            ).is_file()

        summary = report["methods"]["opencv-telea"]["summary"]
        self.assertEqual(summary["composited_changed_outside_mask_pixels"], 0)
        self.assertTrue(preview_exists)

    def test_rejects_empty_method_list(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            annotation_path, image_root = make_page(Path(directory))
            pages = load_cleaning_pages(annotation_path, image_root)

            with self.assertRaises(CleaningBenchmarkError):
                run_cleaning_benchmark(
                    pages, [], Path(directory) / "out", None, LAMA_SCRIPT
                )


class RealAnnotationTests(unittest.TestCase):
    def test_project_annotations_expose_text_regions(self) -> None:
        if not ANNOTATIONS.is_file():
            self.skipTest("project annotation file is not present")

        pages = load_cleaning_pages(ANNOTATIONS, PROJECT_ROOT)

        self.assertEqual(len(pages), 2)
        self.assertTrue(all(page["boxes"] for page in pages))


if __name__ == "__main__":
    unittest.main()
