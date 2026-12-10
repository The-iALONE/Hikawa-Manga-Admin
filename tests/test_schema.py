import unittest

from hikawa_p0.schema import validate_candidate


class CandidateSchemaTests(unittest.TestCase):
    def test_valid_candidate(self) -> None:
        payload = {
            "candidate_type": "faithful",
            "source_english": "Hello.",
            "persian": "سلام.",
            "semantic_notes": [],
            "cultural_notes": [],
            "character_voice_notes": [],
            "uncertainties": [],
        }
        valid, errors = validate_candidate(payload)
        self.assertTrue(valid)
        self.assertEqual(errors, [])

    def test_missing_fields_and_bad_type(self) -> None:
        valid, errors = validate_candidate({"candidate_type": "rewrite"})
        self.assertFalse(valid)
        self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()
