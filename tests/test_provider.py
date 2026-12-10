import json
import unittest
from unittest.mock import patch

from hikawa_p0.provider import OpenAICompatibleProvider


class ProviderTests(unittest.TestCase):
    def test_completion_sends_max_tokens_and_parses_json(self) -> None:
        response_body = json.dumps({
            "choices": [{"message": {"content": '{"persian":"سلام"}'}}],
            "usage": {"completion_tokens": 4},
        }).encode("utf-8")
        provider = OpenAICompatibleProvider(
            "http://localhost/v1",
            "test-model",
            max_tokens=123,
        )

        with patch("hikawa_p0.provider.urllib.request.urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = response_body
            result = provider.complete_json([{"role": "user", "content": "translate"}])

        request = urlopen.call_args.args[0]
        self.assertEqual(json.loads(request.data)["max_tokens"], 123)
        self.assertEqual(result.payload, {"persian": "سلام"})
        self.assertEqual(result.usage["completion_tokens"], 4)

    def test_max_tokens_must_be_positive(self) -> None:
        with self.assertRaises(ValueError):
            OpenAICompatibleProvider("http://localhost/v1", "test-model", max_tokens=0)


if __name__ == "__main__":
    unittest.main()
