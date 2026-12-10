"""Unit tests for core.retriever: known questions retrieve the expected sections."""

import pytest

from policyops_copilot.core.retriever import PolicyIndex, get_index, tokenize


def ids(results):
    return [r["chunk_id"] for r in results]


def test_tokenize_normalises():
    assert tokenize("Can Contractors access prod-logs?") == ["contractor", "access", "prod", "log"]


def test_contractor_production_logs():
    assert "access_control#4" in ids(get_index().search("contractor production logs", top_k=3))


def test_vendor_pii_dpa_ranks_dpa_section_first():
    assert ids(get_index().search("vendor PII DPA", top_k=3))[0] == "vendor_policy#3"


def test_unrelated_query_returns_nothing():
    assert get_index().search("parental leave") == []
    assert get_index().search("what is the") == []  # only stopwords


def test_results_respect_top_k_and_carry_metadata():
    # "DPA" appears in 3 sections, so top_k=2 must cut the list.
    # (Avoid words found in exactly half the chunks: BM25Okapi gives them IDF 0.)
    results = get_index().search("DPA", top_k=2)
    assert len(results) == 2
    assert 0 < len(results) <= 2
    assert {"chunk_id", "doc", "source", "section", "text", "score"} <= results[0].keys()
    assert results == sorted(results, key=lambda r: r["score"], reverse=True)


def test_empty_index_is_rejected():
    with pytest.raises(ValueError):
        PolicyIndex([])
