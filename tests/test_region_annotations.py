import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from hikawa_p0.region_annotations import (
    RegionAnnotationError,
    render_region_annotation_previews,
    validate_region_annotations,
)


class RegionAnnotationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.image_root = self.root / "images"
        self.image_root.mkdir()
        self.image_path = self.image_root / "page.png"
        Image.new("RGB", (100, 80), "white").save(self.image_path)
        self.annotation_path = self.root / "annotations.json"
        self.annotation = {
            "schema_version": 1,
            "annotation_status": "provisional",
            "images": [{
                "image": "page.png",
                "width": 100,
                "height": 80,
                "bubbles": [
                    {
                        "id": "bubble-1",
                        "bbox": [10, 10, 90, 70],
                        "kind": "speech_balloon",
                    },
                ],
                "text_regions": [
                    {
                        "id": "region-1",
                        "bbox": [20, 20, 80, 40],
                        "kind": "dialogue",
                        "bubble_id": "bubble-1",
                        "reading_order_index": 1,
                        "contains_special_mark_ids": ["mark-1"],
                    },
                ],
                "special_marks": [
                    {
                        "id": "mark-1",
                        "bbox": [30, 40, 35, 50],
                        "kind": "punctuation_only",
                        "mark": "ellipsis",
                        "parent_region_id": "region-1",
                        "bubble_id": "bubble-1",
                    },
                ],
            }],
        }
        self.write_annotations()

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def write_annotations(self) -> None:
        self.annotation_path.write_text(
            json.dumps(self.annotation),
            encoding="utf-8",
        )

    def test_valid_annotations_render_review_previews(self) -> None:
        validation = validate_region_annotations(
            self.annotation_path,
            self.image_root,
        )
        previews_directory = self.root / "previews"
        report = render_region_annotation_previews(
            self.annotation_path,
            self.image_root,
            previews_directory,
        )

        self.assertEqual(validation["page_count"], 1)
        self.assertTrue(report["valid"])
        preview = previews_directory / "page-annotated.jpg"
        self.assertTrue(preview.is_file())
        with Image.open(preview) as image:
            self.assertEqual(image.size, (100, 114))

    def test_out_of_bounds_boxes_are_rejected(self) -> None:
        self.annotation["images"][0]["special_marks"][0]["bbox"] = [90, 70, 101, 81]
        self.write_annotations()

        with self.assertRaisesRegex(RegionAnnotationError, "within 100x80"):
            validate_region_annotations(self.annotation_path, self.image_root)

    def test_unknown_bubble_references_are_rejected(self) -> None:
        self.annotation["images"][0]["text_regions"][0]["bubble_id"] = "missing"
        self.write_annotations()

        with self.assertRaisesRegex(RegionAnnotationError, "unknown id"):
            validate_region_annotations(self.annotation_path, self.image_root)

    def test_reading_order_must_be_contiguous(self) -> None:
        self.annotation["images"][0]["text_regions"][0]["reading_order_index"] = 2
        self.write_annotations()

        with self.assertRaisesRegex(RegionAnnotationError, "contiguous from 1"):
            validate_region_annotations(self.annotation_path, self.image_root)

    def test_image_paths_cannot_escape_image_root(self) -> None:
        self.annotation["images"][0]["image"] = "../outside.png"
        self.write_annotations()

        with self.assertRaisesRegex(RegionAnnotationError, "stay within the image root"):
            validate_region_annotations(self.annotation_path, self.image_root)

    def test_declared_dimensions_must_match_source_image(self) -> None:
        self.annotation["images"][0]["width"] = 99
        self.write_annotations()

        with self.assertRaisesRegex(RegionAnnotationError, "source is 100x80"):
            validate_region_annotations(self.annotation_path, self.image_root)


if __name__ == "__main__":
    unittest.main()
