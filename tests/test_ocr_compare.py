import unittest
from types import SimpleNamespace

from hikawa_p0.ocr_compare import (
    _doctr_page_text,
    _engines_for_language,
    _paddle_result_text,
    _summarize,
)


class OcrCompareTests(unittest.TestCase):
    def test_paddle_result_text_orders_horizontal_text_left_to_right(self) -> None:
        result = SimpleNamespace(json={
            "res": {
                "rec_texts": ["right", "left"],
                "rec_polys": [
                    [[50, 10], [90, 10], [90, 30], [50, 30]],
                    [[5, 13], [40, 13], [40, 33], [5, 33]],
                ],
                "rec_scores": [0.8, 0.9],
            }
        })

        text, confidence = _paddle_result_text(result)

        self.assertEqual(text, "left right")
        self.assertEqual(confidence, 0.85)

    def test_doctr_page_text_joins_words_and_averages_confidence(self) -> None:
        page = SimpleNamespace(blocks=[
            SimpleNamespace(lines=[
                SimpleNamespace(words=[
                    SimpleNamespace(value="read", confidence=0.8),
                    SimpleNamespace(value="this", confidence=1.0),
                ]),
                SimpleNamespace(words=[
                    SimpleNamespace(value="next", confidence=0.6),
                ]),
            ])
        ])

        text, confidence = _doctr_page_text(page)

        self.assertEqual(text, "read this next")
        self.assertEqual(confidence, 0.8)

    def test_engines_are_selected_once_for_supported_language(self) -> None:
        engines = ["easyocr_en", "paddleocr_en", "doctr_en", "easyocr_ja"]

        self.assertEqual(
            _engines_for_language(engines, "en"),
            ["easyocr_en", "paddleocr_en", "doctr_en"],
        )
        self.assertEqual(
            _engines_for_language(engines, "ja"),
            ["easyocr_ja"],
        )

    def test_summary_includes_word_error_rate_when_available(self) -> None:
        results = [
            {
                "engine": "doctr_en",
                "variant": "clean",
                "exact_match": True,
                "cer": 0.0,
                "wer": 0.0,
                "elapsed_seconds": 1.0,
                "confidence": 0.9,
            },
            {
                "engine": "doctr_en",
                "variant": "small",
                "exact_match": False,
                "cer": 0.1,
                "wer": 0.2,
                "elapsed_seconds": 2.0,
                "confidence": 0.8,
            },
        ]

        self.assertEqual(_summarize(results)["doctr_en"]["mean_wer"], 0.1)


if __name__ == "__main__":
    unittest.main()
