"""@tool query_json(dataset: str, field: str, value: str) -> list of records.

Wraps core.records. Every returned record keeps its ID (vendor_id / grant_id).
Bad dataset/field names return an error message the model can use to retry.
"""
