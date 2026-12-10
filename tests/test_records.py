"""Unit tests for core.records: matching rules and name validation."""

import pytest

from policyops_copilot.core.records import RecordQueryError, query_records


def ids(records, key):
    return [r[key] for r in records]


def test_list_field_contains_case_insensitive():
    expected = ["V-001", "V-002", "V-004", "V-005", "V-009"]
    assert ids(query_records("vendors", "data_access", "PII"), "vendor_id") == expected
    assert ids(query_records("vendors", "data_access", "pii"), "vendor_id") == expected


def test_boolean_field_from_string():
    assert ids(query_records("vendors", "dpa_signed", "false"), "vendor_id") == ["V-004", "V-006", "V-008", "V-009"]


def test_string_field_exact_match():
    assert ids(query_records("access_grants", "system", "prod-logs"), "grant_id") == ["G-001", "G-004", "G-006"]


def test_no_match_returns_empty_list():
    assert query_records("vendors", "name", "Nonexistent Corp") == []


def test_unknown_field_lists_valid_fields():
    with pytest.raises(RecordQueryError, match="Valid fields:.*vendor_id"):
        query_records("vendors", "colour", "red")


@pytest.mark.parametrize("name", ["customers", "../../.env"])
def test_unknown_or_unsafe_dataset_rejected(name):
    with pytest.raises(RecordQueryError, match="Available datasets"):
        query_records(name, "name", "x")
