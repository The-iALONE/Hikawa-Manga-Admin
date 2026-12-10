import tempfile
import unittest
from pathlib import Path

from hikawa_p0.region_benchmark import (
    _box_metrics,
    _detect_easyocr_text_lines,
    _group_text_lines,
    _group_text_lines_by_bubble,
    _grouped_region_order_boxes,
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

    def test_group_text_lines_joins_lines_inside_regions_but_keeps_bubbles_separate(self) -> None:
        boxes = [
            (10, 10, 90, 30),
            (20, 35, 80, 55),
            (200, 10, 280, 30),
        ]

        grouped = _group_text_lines(boxes, "horizontal_ltr")

        self.assertEqual(set(grouped), {(10, 10, 90, 55), (200, 10, 280, 30)})

    def test_group_text_lines_does_not_merge_nearby_side_by_side_regions(self) -> None:
        boxes = [(10, 10, 90, 30), (110, 10, 190, 30)]

        grouped = _group_text_lines(boxes, "horizontal_ltr")

        self.assertEqual(set(grouped), set(boxes))

    def test_group_text_lines_supports_vertical_japanese_columns(self) -> None:
        boxes = [
            (50, 10, 70, 80),
            (75, 15, 95, 85),
            (200, 10, 220, 80),
        ]

        grouped = _group_text_lines(boxes, "vertical_rtl")

        self.assertEqual(set(grouped), {(50, 10, 95, 85), (200, 10, 220, 80)})

    def test_group_text_lines_by_bubble_unions_lines_and_keeps_unassigned_detections(self) -> None:
        bubbles = [(0, 0, 100, 100), (200, 0, 300, 100)]
        lines = [
            (20, 20, 80, 40),
            (20, 45, 80, 65),
            (220, 20, 280, 40),
            (120, 50, 140, 70),
        ]

        grouped = _group_text_lines_by_bubble(lines, bubbles)

        self.assertEqual(
            set(grouped),
            {(20, 20, 80, 65), (220, 20, 280, 40), (120, 50, 140, 70)},
        )

    def test_grouped_text_order_uses_bubble_positions_not_text_baselines(self) -> None:
        groups = [(10, 80, 40, 90), (210, 10, 240, 20)]
        bubbles = [(0, 0, 100, 100), (200, 0, 300, 100)]

        order_boxes = _grouped_region_order_boxes(groups, bubbles)

        self.assertEqual(_reading_order(groups, "horizontal_ltr"), [1, 0])
        self.assertEqual(_reading_order(order_boxes, "horizontal_ltr"), [0, 1])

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
