import tempfile
import unittest
from pathlib import Path

from hikawa_p0.dataset import load_dialogues


class DatasetTests(unittest.TestCase):
    def test_dataset_loads_and_requires_fields(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dialogues.jsonl"
            path.write_text(
                '{"id":"x","category":"ordinary","source_english":"Hi",'
                '"reference_persian":"سلام","character":"friend"}\n',
                encoding="utf-8",
            )
            records = load_dialogues(path)
            self.assertEqual(len(records), 1)

    def test_missing_field_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dialogues.jsonl"
            path.write_text(
                '{"id":"x","category":"ordinary","source_english":"Hi"}\n',
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_dialogues(path)


if __name__ == "__main__":
    unittest.main()
