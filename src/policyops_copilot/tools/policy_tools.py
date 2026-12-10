"""Strands tool that lets an agent search the policy documents.

The docstring of search_policies is what the LLM reads to decide when and how to call it
(Strands sends everything except the Args section as the tool description).
"""

from strands import tool

from policyops_copilot.core.retriever import get_index

MAX_TOP_K = 5  # keep tool results small enough for the model's context


@tool
def search_policies(query: str, top_k: int = 3) -> list[dict]:
    """Search the company's internal policy documents and return the most relevant sections.

    Use this for any question about rules: what is allowed, required, or forbidden for
    employees, contractors, vendors, systems, or data types (PII, Confidential, Public).
    Policies available: Access Control Standard, Data Classification Policy,
    Third-Party and Vendor Policy.

    Write the query as a few keywords, e.g. "contractor access production logs" or
    "vendor PII DPA". If results look off-topic, search again with different keywords.

    Args:
        query: Keywords describing the rule you are looking for.
        top_k: Number of sections to return (1-5). Default 3.

    Returns:
        A list of sections, best match first. Each has: chunk_id, doc (policy title),
        section (heading), text, score. Cite answers as "<doc>, <section>".
        An empty list means no policy text matched: say so, do not guess.
    """
    top_k = max(1, min(top_k, MAX_TOP_K))
    return get_index().search(query, top_k)
