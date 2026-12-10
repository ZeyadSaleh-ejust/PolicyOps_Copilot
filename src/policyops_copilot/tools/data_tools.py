"""Strands tool that lets an agent query the JSON operational records.

The docstring of query_json is what the LLM reads to decide when and how to call it
(Strands sends everything except the Args section as the tool description).
"""

from strands import tool

from policyops_copilot.core.records import RecordQueryError, query_records


@tool
def query_json(dataset: str, field: str, value: str) -> list[dict] | dict:
    """Find records in a JSON dataset where one field matches a value.

    Datasets and fields:
    - vendors: vendor_id, name, data_access (list, e.g. PII, confidential, financial, logs,
      telemetry, marketing, public), risk_tier (low | medium | high), dpa_signed (true | false)
    - access_grants: grant_id, principal, principal_type (employee | contractor),
      system (e.g. prod-logs, customer-db, staging-app, wiki, hr-portal, finance-system),
      access_level (read | write | admin), expires_at (YYYY-MM-DD)

    Matching is exact but case-insensitive. For list fields such as data_access, a record
    matches if the list contains the value.
    Only one field can be filtered per call. For two conditions (e.g. contractors on
    prod-logs), query one field and filter the returned records yourself.

    Args:
        dataset: "vendors" or "access_grants".
        field: The field to filter on, e.g. "data_access".
        value: The value to match, e.g. "PII".

    Returns:
        A list of full matching records, each with its ID (vendor_id or grant_id); cite these IDs.
        An empty list means no record matched. On a wrong dataset or field name, an error
        that lists the valid names: fix the call and try again.
    """
    try:
        return query_records(dataset, field, value)
    except RecordQueryError as exc:
        # Strands' documented error format: the model reads the message and can retry.
        return {"status": "error", "content": [{"text": str(exc)}]}
