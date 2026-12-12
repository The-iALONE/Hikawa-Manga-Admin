"""Outbound webhooks for key pipeline events, delivered by Svix.

Svix stores the customer endpoints and owns delivery: it signs every request
with Standard Webhooks headers, retries failed deliveries and keeps the
delivery log. This module only builds the client and creates one message per
key event.
"""

import os
from datetime import datetime, timezone
from typing import Any

from svix.api import MessageIn, Svix

API_KEY_ENV = "SVIX_API_KEY"

EVENT_BENCHMARK_COMPLETED = "benchmark.completed"
EVENT_OCR_COMPARISON_COMPLETED = "ocr.comparison.completed"


class WebhookError(RuntimeError):
    """Raised when a key event cannot be sent to Svix."""


def build_client(api_key: str | None = None) -> Svix:
    key = api_key or os.getenv(API_KEY_ENV, "")
    if not key:
        raise WebhookError(
            f"{API_KEY_ENV} is not set; copy .env.example and export the value"
        )
    return Svix(key)


def send_event(
    client: Svix,
    app_id: str,
    event_type: str,
    payload: dict[str, Any],
    event_id: str | None = None,
) -> dict[str, Any]:
    message = MessageIn(
        event_type=event_type,
        event_id=event_id,
        payload={"type": event_type, **payload},
    )
    try:
        created = client.message.create(app_id, message)
    except Exception as exc:
        raise WebhookError(f"Svix did not accept the message: {exc}") from exc
    return {
        "app_id": app_id,
        "event_type": event_type,
        "message_id": created.id,
    }


def _benchmark_payload(report: dict[str, Any]) -> dict[str, Any]:
    return {
        "timestamp": report.get("timestamp"),
        "dataset": report.get("dataset"),
        "record_count": report.get("record_count"),
        "provider": report.get("provider"),
        "strategies": {
            name: {key: value for key, value in summary.items() if key != "entries"}
            for name, summary in report.get("strategies", {}).items()
        },
    }


def send_benchmark_completed(
    app_id: str,
    report: dict[str, Any],
    api_key: str | None = None,
) -> dict[str, Any]:
    """Send the benchmark.completed key event for a finished benchmark run."""
    client = build_client(api_key)
    timestamp = report.get("timestamp") or datetime.now(timezone.utc).isoformat()
    return send_event(
        client,
        app_id,
        EVENT_BENCHMARK_COMPLETED,
        _benchmark_payload(report),
        event_id=f"benchmark-completed-{timestamp}",
    )


def send_ocr_comparison_completed(
    app_id: str,
    report: dict[str, Any],
    api_key: str | None = None,
) -> dict[str, Any]:
    """Send the ocr.comparison.completed key event for a finished comparison."""
    client = build_client(api_key)
    timestamp = report.get("timestamp") or datetime.now(timezone.utc).isoformat()
    return send_event(
        client,
        app_id,
        EVENT_OCR_COMPARISON_COMPLETED,
        {
            "timestamp": timestamp,
            "sample_count": report.get("sample_count"),
            "engines": report.get("engines"),
        },
        event_id=f"ocr-comparison-completed-{timestamp}",
    )
