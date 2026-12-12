import unittest
from pathlib import Path

from hikawa_p0.bubble_fit import (
    BubbleFitError,
    fit_text,
    load_bubble_boxes,
    load_persian_texts,
    run_bubble_fit,
    wrap_text,
)

TAHOMA = Path(r"C:\Windows\Fonts\tahoma.ttf")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
ANNOTATIONS = PROJECT_ROOT / "reports" / "manga-test-dep-region-annotations.json"
DATASET = PROJECT_ROOT / "benchmarks" / "data" / "dialogues.jsonl"


class WrapTextTests(unittest.TestCase):
    def test_wraps_when_line_exceeds_width(self) -> None:
        lines = wrap_text("one two three four", lambda value: len(value) * 10, 90)

        self.assertEqual(lines, ["one two", "three", "four"])

    def test_keeps_single_word_wider_than_box(self) -> None:
        lines = wrap_text("verylongword short", lambda value: len(value) * 10, 30)

        self.assertEqual(lines, ["verylongword", "short"])

    def test_single_short_word_stays_one_line(self) -> None:
        self.assertEqual(wrap_text("short", lambda value: len(value) * 10, 100), ["short"])


class ErrorTests(unittest.TestCase):
    def test_rejects_missing_font(self) -> None:
        with self.assertRaises(BubbleFitError):
            fit_text("سلام", Path("does-not-exist.ttf"), 200, 120)

    def test_rejects_box_smaller_than_padding(self) -> None:
        with self.assertRaises(BubbleFitError):
            fit_text("سلام", TAHOMA, 10, 10, padding_px=6)

    def test_rejects_empty_text(self) -> None:
        with self.assertRaises(BubbleFitError):
            fit_text("   ", TAHOMA, 200, 120)

    def test_rejects_unknown_annotation_schema(self) -> None:
        with self.assertRaises(BubbleFitError):
            load_bubble_boxes(PROJECT_ROOT / "pyproject.toml")


@unittest.skipUnless(TAHOMA.is_file(), "Tahoma font not available")
class FitTextTests(unittest.TestCase):
    def test_large_box_fits_at_max_size(self) -> None:
        result = fit_text("سلام", TAHOMA, 400, 300, max_font_size=24)

        self.assertTrue(result["fits"])
        self.assertEqual(result["font_size"], 24)
        self.assertIsNone(result["overflow_ratio"])

    def test_small_box_shrinks_and_reports_overflow(self) -> None:
        text = "باید قبل از شدیدتر شدن باران برویم"
        result = fit_text(text, TAHOMA, 90, 60, max_font_size=24, min_font_size=8)

        self.assertLessEqual(result["font_size"], 24)
        self.assertGreaterEqual(result["font_size"], 8)
        if not result["fits"]:
            self.assertGreater(result["overflow_ratio"], 1.0)

    def test_longer_text_needs_smaller_font(self) -> None:
        short = fit_text("سلام", TAHOMA, 200, 120, max_font_size=28)
        long = fit_text(
            "باید قبل از شدیدتر شدن باران برویم و به خانه برگردیم",
            TAHOMA,
            200,
            120,
            max_font_size=28,
        )

        self.assertGreaterEqual(short["font_size"], long["font_size"])


@unittest.skipUnless(TAHOMA.is_file(), "Tahoma font not available")
class RunBubbleFitTests(unittest.TestCase):
    def test_report_covers_every_text_box_pair(self) -> None:
        texts = [{"id": "t1", "text": "سلام"}, {"id": "t2", "text": "خداحافظ"}]
        boxes = [
            {"bubble_id": "b1", "image": "page.jpg", "bbox": [0, 0, 300, 200], "width": 300, "height": 200},
            {"bubble_id": "b2", "image": "page.jpg", "bbox": [0, 0, 200, 150], "width": 200, "height": 150},
        ]

        report = run_bubble_fit(texts, boxes, TAHOMA)

        self.assertTrue(report["raqm_available"])
        self.assertEqual(report["case_count"], 4)
        self.assertEqual(
            report["summary"]["fitted_count"] + report["summary"]["overflow_count"], 4
        )

    def test_flags_fitted_text_below_readable_size(self) -> None:
        texts = [{"id": "t1", "text": "باید قبل از شدیدتر شدن باران برویم"}]
        boxes = [
            {
                "bubble_id": "b1",
                "image": "page.jpg",
                "bbox": [0, 0, 120, 60],
                "width": 120,
                "height": 60,
            }
        ]

        report = run_bubble_fit(
            texts, boxes, TAHOMA, max_font_size=40, readable_font_size=20
        )

        summary = report["summary"]
        self.assertEqual(summary["below_readable_count"], summary["fitted_count"])
        self.assertEqual(
            len(summary["below_readable_cases"]), summary["below_readable_count"]
        )


class LoaderTests(unittest.TestCase):
    def test_loads_tracked_bubble_boxes(self) -> None:
        boxes = load_bubble_boxes(ANNOTATIONS)

        self.assertGreaterEqual(len(boxes), 1)
        self.assertGreater(boxes[0]["width"], 0)
        self.assertGreater(boxes[0]["height"], 0)

    def test_loads_persian_reference_texts(self) -> None:
        texts = load_persian_texts(DATASET, limit=3)

        self.assertEqual(len(texts), 3)
        self.assertTrue(all(text["text"] for text in texts))


if __name__ == "__main__":
    unittest.main()
