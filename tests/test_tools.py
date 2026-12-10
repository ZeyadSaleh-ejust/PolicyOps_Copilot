"""Unit tests for the @tool functions. No LLM: decorated tools can be called like normal functions."""

from policyops_copilot.core.records import query_records
from policyops_copilot.core.retriever import get_index
from policyops_copilot.tools.data_tools import query_json
from policyops_copilot.tools.policy_tools import search_policies


# --- what the model sees -------------------------------------------------------------

def test_tool_specs_expose_name_description_and_parameters():
    for tool_fn, params in [(search_policies, {"query", "top_k"}), (query_json, {"dataset", "field", "value"})]:
        spec = tool_fn.tool_spec
        assert spec["name"] == tool_fn.tool_name
        assert params == set(spec["inputSchema"]["json"]["properties"])
        assert "Args:" not in spec["description"]  # Args go into the parameter schema instead


def test_query_json_description_lists_datasets():
    description = query_json.tool_spec["description"]
    assert "vendors" in description and "access_grants" in description


def test_required_parameters():
    assert set(query_json.tool_spec["inputSchema"]["json"]["required"]) == {"dataset", "field", "value"}
    assert search_policies.tool_spec["inputSchema"]["json"]["required"] == ["query"]  # top_k has a default


# --- search_policies -----------------------------------------------------------------

def test_search_policies_matches_core():
    assert search_policies("vendor PII DPA") == get_index().search("vendor PII DPA", 3)


def test_search_policies_clamps_top_k():
    assert len(search_policies("vendor", top_k=50)) <= 5
    assert len(search_policies("DPA", top_k=0)) == 1


def test_search_policies_no_match_is_empty_list():
    assert search_policies("parental leave") == []


# --- query_json ----------------------------------------------------------------------

def test_query_json_matches_core():
    assert query_json("vendors", "data_access", "PII") == query_records("vendors", "data_access", "PII")


def test_query_json_bad_field_returns_error_instead_of_raising():
    result = query_json("vendors", "colour", "red")
    assert result["status"] == "error"
    assert "Valid fields" in result["content"][0]["text"]


def test_query_json_bad_dataset_returns_error():
    result = query_json("customers", "name", "x")
    assert result["status"] == "error"
    assert "Available datasets" in result["content"][0]["text"]
