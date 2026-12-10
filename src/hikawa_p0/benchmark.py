import json
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .dataset import load_dialogues
from .provider import OpenAICompatibleProvider
from .schema import CANDIDATE_TYPES, validate_candidate


def _system_message() -> str:
    return (
        "You translate manga dialogue from English to Persian. "
        "Return valid JSON only. Do not invent plot facts. "
        "Create each requested candidate directly from the English source, "
        "not by rewriting another candidate. Return exactly the requested "
        "JSON structure. semantic_notes, cultural_notes, character_voice_notes, "
        "and uncertainties must always be arrays of strings, including when "
        "there are no notes (use an empty array, never a string)."
    )


def _candidate_request(
    record: dict[str, Any], candidate_type: str
) -> list[dict[str, str]]:
    data = {
        "task": "Create exactly one Persian translation candidate.",
        "candidate_type": candidate_type,
        "source_english": record["source_english"],
        "character_context": record["character"],
        "required_json": {
            "candidate_type": "faithful|natural|localized",
            "source_english": "string",
            "persian": "string",
            "semantic_notes": ["string"],
            "cultural_notes": ["string"],
            "character_voice_notes": ["string"],
            "uncertainties": ["string"],
        },
    }
    return [
        {"role": "system", "content": _system_message()},
        {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
    ]


def _all_candidates_request(record: dict[str, Any]) -> list[dict[str, str]]:
    data = {
        "task": (
            "Create all three candidate translations independently from the "
            "English source and context."
        ),
        "source_english": record["source_english"],
        "character_context": record["character"],
        "candidate_types": ["faithful", "natural", "localized"],
        "required_json": {
            "candidates": [
                {
                    "candidate_type": "faithful|natural|localized",
                    "source_english": "string",
                    "persian": "string",
                    "semantic_notes": ["string"],
                    "cultural_notes": ["string"],
                    "character_voice_notes": ["string"],
                    "uncertainties": ["string"],
                }
            ]
        },
    }
    return [
        {"role": "system", "content": _system_message()},
        {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
    ]


def _validate_many(payload: dict[str, Any]) -> tuple[bool, list[str]]:
    candidates = payload.get("candidates")
    if not isinstance(candidates, list):
        return False, ["candidates must be an array"]
    errors = []
    seen = set()
    for index, candidate in enumerate(candidates):
        valid, candidate_errors = validate_candidate(candidate)
        if not valid:
            errors.extend(f"candidate[{index}]: {error}" for error in candidate_errors)
            continue
        candidate_type = candidate["candidate_type"]
        if candidate_type in seen:
            errors.append(f"duplicate candidate_type: {candidate_type}")
        seen.add(candidate_type)
    if seen != CANDIDATE_TYPES:
        errors.append("response must contain exactly faithful, natural, and localized")
    return not errors, errors


def _summarize(entries: list[dict[str, Any]]) -> dict[str, Any]:
    calls = [call for entry in entries for call in entry["calls"]]
    elapsed = [call["elapsed_seconds"] for call in calls]
    completion = [
        call["usage"]["completion_tokens"]
        for call in calls
        if isinstance(call["usage"].get("completion_tokens"), (int, float))
    ]
    prompt = [
        call["usage"]["prompt_tokens"]
        for call in calls
        if isinstance(call["usage"].get("prompt_tokens"), (int, float))
    ]
    total_elapsed = sum(elapsed)
    total_completion = sum(completion)
    return {
        "request_count": len(calls),
        "valid_response_count": sum(1 for call in calls if call["valid"]),
        "failed_record_count": sum(1 for entry in entries if "error" in entry),
        "total_elapsed_seconds": round(total_elapsed, 3),
        "mean_request_seconds": round(sum(elapsed) / len(elapsed), 3) if elapsed else None,
        "completion_tokens": total_completion if completion else None,
        "prompt_tokens": sum(prompt) if prompt else None,
        "aggregate_completion_tokens_per_second": (
            round(total_completion / total_elapsed, 3)
            if completion and total_elapsed
            else None
        ),
    }


def run_benchmark(
    provider: OpenAICompatibleProvider,
    dataset: Path,
    limit: int,
    strategy: str,
) -> dict[str, Any]:
    records = load_dialogues(dataset)[:limit]
    strategies = ("one_call", "three_calls") if strategy == "both" else (strategy,)
    report: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
        },
        "provider": {"base_url": provider.base_url, "model": provider.model},
        "dataset": str(dataset),
        "record_count": len(records),
        "strategies": {},
    }
    for name in strategies:
        entries = []
        for record in records:
            calls = []
            try:
                if name == "one_call":
                    response = provider.complete_json(_all_candidates_request(record))
                    valid, errors = _validate_many(response.payload)
                    calls.append({
                        "payload": response.payload,
                        "elapsed_seconds": response.elapsed_seconds,
                        "usage": response.usage,
                        "valid": valid,
                        "validation_errors": errors,
                    })
                else:
                    for candidate_type in ("faithful", "natural", "localized"):
                        response = provider.complete_json(
                            _candidate_request(record, candidate_type)
                        )
                        valid, errors = validate_candidate(response.payload)
                        if response.payload.get("candidate_type") != candidate_type:
                            valid = False
                            errors.append(
                                f"expected {candidate_type}, got "
                                f"{response.payload.get('candidate_type')}"
                            )
                        calls.append({
                            "candidate_type": candidate_type,
                            "payload": response.payload,
                            "elapsed_seconds": response.elapsed_seconds,
                            "usage": response.usage,
                            "valid": valid,
                            "validation_errors": errors,
                        })
                entries.append({"record_id": record["id"], "calls": calls})
            except Exception as error:
                entries.append({
                    "record_id": record["id"],
                    "calls": calls,
                    "error": f"{type(error).__name__}: {error}",
                })
        summary = _summarize(entries)
        summary["entries"] = entries
        report["strategies"][name] = summary
    return report


def write_report(report: dict[str, Any], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")