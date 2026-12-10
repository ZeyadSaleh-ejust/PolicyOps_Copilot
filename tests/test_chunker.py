"""Unit tests for core.chunker: one chunk per "##" section, correct metadata."""

from policyops_copilot.config import POLICIES_DIR
from policyops_copilot.core.chunker import chunk_markdown, load_chunks


def test_real_policies_one_chunk_per_section():
    chunks = load_chunks(POLICIES_DIR)
    # access_control: 7 sections, data_classification: 5, vendor_policy: 6
    assert len(chunks) == 18
    assert len({c["chunk_id"] for c in chunks}) == len(chunks)  # ids are unique


def test_chunk_metadata():
    by_id = {c["chunk_id"]: c for c in load_chunks(POLICIES_DIR)}
    chunk = by_id["access_control#4"]
    assert chunk["doc"] == "Access Control Standard"
    assert chunk["source"] == "access_control.md"
    assert chunk["section"] == "4. Contractor Access"
    assert "Contractors must not be granted access to production logs" in chunk["text"]
    assert "## 5." not in chunk["text"]  # stops at the next section


def test_preamble_kept_and_subsections_stay_in_parent():
    md = "# Title\nIntro line.\n## 1. First\nBody one.\n### 1.1 Sub\nSub body.\n## 2. Second\nBody two.\n"
    chunks = chunk_markdown(md, "demo.md")
    assert [c["section"] for c in chunks] == ["Overview", "1. First", "2. Second"]
    assert "Sub body." in chunks[1]["text"]
    assert all(c["doc"] == "Title" for c in chunks)


def test_empty_sections_are_skipped():
    chunks = chunk_markdown("# T\n## Empty\n\n## Full\ntext\n", "t.md")
    assert [c["section"] for c in chunks] == ["Full"]
    assert chunks[0]["chunk_id"] == "t#1"
