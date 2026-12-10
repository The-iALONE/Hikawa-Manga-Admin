import unittest

from hikawa_p0.ocr_poc import (
    levenshtein_distance,
    normalize_for_cer,
    order_horizontal_detections,
)


class OcrPocTests(unittest.TestCase):
    def test_levenshtein_distance_counts_insertions_deletions_and_substitutions(self) -> None:
        self.assertEqual(levenshtein_distance("kitten", "sitting"), 3)

    def test_cer_normalization_ignores_whitespace_and_width_variants(self) -> None:
        self.assertEqual(normalize_for_cer(" Chapter ３ "), "chapter3")

    def test_horizontal_detections_follow_x_even_with_small_vertical_offset(self) -> None:
        right = ([[[522, 62], [836, 62], [836, 116], [522, 116]], "right", 0.99])
        left = ([[[140, 64], [500, 64], [500, 118], [140, 118]], "left", 0.99])

        self.assertEqual(
            [detection[1] for detection in order_horizontal_detections([right, left])],
            ["left", "right"],
        )


if __name__ == "__main__":
    unittest.main()
