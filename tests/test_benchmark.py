import json
import tempfile
import unittest
from pathlib import Path

from hikawa_p0.benchmark import run_benchmark
from hikawa_p0.provider import ProviderResult


class FakeProvider:
    base_url = "http://local"
    model = "fake"

    def __init__(self) -> None:
        self.request_count = 0

    def complete_json(self, messages):
        self.request_count += 1
        request = json.loads(messages[1]["content"])
        if "candidate_types" in request:
            candidates = [
                candidate(request["source_english"], candidate_type)
                for candidate_type in request["candidate_types"]
            ]
            payload = {"candidates": candidates}
        else:
            payload = candidate(request["source_english"], request["candidate_type"])
        return ProviderResult(payload, 0.5, {"completion_tokens": 12, "prompt_tokens": 20})


def candidate(source: str, candidate_type: str) -> dict:
    return {
        "candidate_type": candidate_type,
        "source_english": source,
        "persian": "ترجمه",
        "semantic_notes": [],
        "cultural_notes": [],
        "character_voice_notes": [],
        "uncertainties": [],
    }


class BenchmarkTests(unittest.TestCase):
    def test_runs_both_strategies_over_same_records(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            dataset = Path(directory) / "dialogues.jsonl"
            dataset.write_text(
                '{"id":"x","category":"ordinary","source_english":"Hi",'
                '"reference_persian":"سلام","character":"friend"}\n',
                encoding="utf-8",
            )
            provider = FakeProvider()
            report = run_benchmark(provider, dataset, 1, "both")

        self.assertEqual(provider.request_count, 4)
        self.assertEqual(report["strategies"]["one_call"]["valid_response_count"], 1)
        self.assertEqual(report["strategies"]["three_calls"]["valid_response_count"], 3)


if __name__ == "__main__":
    unittest.main()
