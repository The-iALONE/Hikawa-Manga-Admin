import json
from typing import Any


CANDIDATE_TYPES = {"faithful", "natural", "localized"}
REQUIRED_FIELDS = {
    "candidate_type",
    "source_english",
    "persian",
    "semantic_notes",
    "cultural_notes",
    "character_voice_notes",
    "uncertainties",
}


def validate_candidate(payload: Any) -> tuple[bool, list[str]]:
    if not isinstance(payload, dict):
        return False, ["payload must be a JSON object"]

    errors = []
    missing = sorted(REQUIRED_FIELDS - payload.keys())
    if missing:
        errors.append("missing fields: " + ", ".join(missing))

    candidate_type = payload.get("candidate_type")
    if candidate_type not in CANDIDATE_TYPES:
        errors.append("candidate_type must be faithful, natural, or localized")

    for field in ("source_english", "persian"):
        if not isinstance(payload.get(field), str) or not payload[field].strip():
            errors.append(field + " must be a non-empty string")

    for field in (
        "semantic_notes",
        "cultural_notes",
        "character_voice_notes",
        "uncertainties",
    ):
        if not isinstance(payload.get(field), list):
            errors.append(field + " must be an array")
        elif not all(isinstance(item, str) for item in payload[field]):
            errors.append(field + " must contain only strings")

    return not errors, errors


def parse_json_object(text: str) -> dict[str, Any]:
    value = json.loads(text)
    if not isinstance(value, dict):
        raise ValueError("provider response must be a JSON object")
    return value
