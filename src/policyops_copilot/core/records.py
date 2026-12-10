"""Load a JSON dataset from data/records and return the records whose field matches a value.

Matching (the value always arrives as a string from the LLM):
- case-insensitive: "pii" matches "PII", "false" matches False
- list fields (e.g. data_access): match if any item matches
"""

import json
from typing import Any

from policyops_copilot.config import RECORDS_DIR


class RecordQueryError(ValueError):
    """Bad dataset or field name. The message lists the valid options so the model can retry."""


def _matches(actual: Any, wanted: str) -> bool:
    if isinstance(actual, list):  # e.g. ["PII", "telemetry"]
        return any(_matches(item, wanted) for item in actual)
    return str(actual).lower() == wanted  # str(False) -> "False" -> "false"


def query_records(dataset: str, field: str, value: str) -> list[dict[str, Any]]:
    """Return all records in `dataset` whose `field` matches `value`."""
    # Only accept names of files that really exist (also blocks names like "../../.env").
    datasets = sorted(p.stem for p in RECORDS_DIR.glob("*.json"))
    if dataset not in datasets:
        raise RecordQueryError(f"Unknown dataset {dataset!r}. Available datasets: {', '.join(datasets)}")

    records = json.loads((RECORDS_DIR / f"{dataset}.json").read_text(encoding="utf-8"))

    fields = sorted(records[0])
    if field not in fields:
        raise RecordQueryError(f"Unknown field {field!r} for {dataset!r}. Valid fields: {', '.join(fields)}")

    wanted = value.strip().lower()
    return [r for r in records if _matches(r[field], wanted)]
