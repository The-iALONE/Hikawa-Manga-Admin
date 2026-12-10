import tempfile
import unittest
from pathlib import Path

from hikawa_p0.region_benchmark import (
    _box_metrics,
    _detect_easyocr_text_lines,
    _reading_order,
    run_region_benchmark,
)


ROOT = Path(__file__).resolve().parents[1]
OCR_DATASET = ROOT / "benchmarks" / "data" / "ocr_regions.jsonl"


class RegionBenchmarkTests(unittest.TestCase):
    def test_box_metrics_count_a_merged_detection_as_one_match_and_one_merge(self) -> None:
        expected = [(0, 0, 20, 20), (30, 0, 50, 20)]
        predicted = [(0, 0, 50, 20)]

        metrics = _box_metrics(predicted, expected, 0.3)

        self.assertEqual(metrics["true_positives"], 1)
        self.assertEqual(metrics["false_negatives"], 1)
        self.assertEqual(metrics["false_merge_count"], 1)

    def test_box_matching_maximizes_matches_when_boxes_overlap_ambiguously(self) -> None:
        expected = [(0, 0, 100, 100), (100, 0, 200, 100)]
        predicted = [(0, 0, 160, 100), (0, 0, 60, 100)]

        metrics = _box_metrics(predicted, expected, 0.29)

        self.assertEqual(metrics["true_positives"], 2)
        self.assertEqual(metrics["false_negatives"], 0)

    def test_reading_order_supports_horizontal_and_vertical_manga_layouts(self) -> None:
        boxes = [
            (10, 10, 30, 30),
            (70, 10, 90, 30),
            (10, 50, 30, 70),
            (70, 50, 90, 70),
        ]

        self.assertEqual(
            _reading_order(boxes, "horizontal_ltr"),
            [0, 1, 2, 3],
        )
        self.assertEqual(
            _reading_order(boxes, "horizontal_rtl"),
            [1, 0, 3, 2],
        )
        self.assertEqual(
            _reading_order(boxes, "vertical_rtl"),
            [1, 3, 0, 2],
        )

    def test_easyocr_detector_boxes_are_normalized_to_xyxy(self) -> None:
        class FakeReader:
            def detect(self, image, min_size):
                return (
                    [[[10, 30, 40, 60]]],
                    [[[[70, 80], [90, 80], [90, 100], [70, 100]]]],
                )

        boxes = _detect_easyocr_text_lines(FakeReader(), Path("synthetic.png"))

        self.assertEqual(boxes, [(10, 40, 30, 60), (70, 80, 90, 100)])

    def test_synthetic_page_benchmark_reports_detection_and_order_metrics(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            report = run_region_benchmark(
                dataset=OCR_DATASET,
                image_directory=Path(temporary_directory),
                limit_per_language=6,
            )

        self.assertEqual(report["record_count"], 12)
        self.assertEqual(report["page_count"], 2)
        self.assertEqual(report["summary"]["bubble_detection"]["precision"], 1.0)
        self.assertEqual(report["summary"]["bubble_detection"]["recall"], 1.0)
        self.assertEqual(report["summary"]["text_detection"]["precision"], 1.0)
        self.assertEqual(report["summary"]["text_detection"]["recall"], 1.0)
        self.assertEqual(report["summary"]["reading_order"]["page_exact_accuracy"], 1.0)


if __name__ == "__main__":
    unittest.main()
