import json
from pathlib import Path
from typing import Any


REQUIRED_DATASET_FIELDS = {
    "id",
    "category",
    "source_english",
    "reference_persian",
    "character",
}


def load_dialogues(path: Path) -> list[dict[str, Any]]:
    records = []
    with path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            record = json.loads(line)
            missing = REQUIRED_DATASET_FIELDS - record.keys()
            if missing:
                raise ValueError(
                    f"{path}:{line_number}: missing fields: {', '.join(sorted(missing))}"
                )
            records.append(record)
    if not records:
        raise ValueError(f"{path}: dataset is empty")
    return records
