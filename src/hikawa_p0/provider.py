import json
import os
import urllib.request
from dataclasses import dataclass
from time import perf_counter
from typing import Any


@dataclass(frozen=True)
class ProviderResult:
    payload: dict[str, Any]
    elapsed_seconds: float
    usage: dict[str, Any]


class OpenAICompatibleProvider:
    def __init__(
        self,
        base_url: str,
        model: str,
        api_key_env: str = "",
        timeout_seconds: int = 120,
        max_tokens: int = 384,
    ) -> None:
        if max_tokens < 1:
            raise ValueError("max_tokens must be greater than zero")
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key_env = api_key_env
        self.timeout_seconds = timeout_seconds
        self.max_tokens = max_tokens

    def complete_json(self, messages: list[dict[str, str]]) -> ProviderResult:
        headers = {"Content-Type": "application/json"}
        if self.api_key_env:
            api_key = os.getenv(self.api_key_env)
            if not api_key:
                raise RuntimeError(
                    f"missing environment variable {self.api_key_env}; "
                    "API keys must never be embedded in source"
                )
            headers["Authorization"] = "Bearer " + api_key

        body = json.dumps(
            {
                "model": self.model,
                "messages": messages,
                "temperature": 0,
                "max_tokens": self.max_tokens,
                "response_format": {"type": "json_object"},
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=body,
            headers=headers,
            method="POST",
        )

        started = perf_counter()
        with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
            raw = json.loads(response.read().decode("utf-8"))
        elapsed = perf_counter() - started

        content = raw["choices"][0]["message"]["content"]
        payload = json.loads(content)
        return ProviderResult(
            payload=payload,
            elapsed_seconds=elapsed,
            usage=raw.get("usage", {}),
        )
