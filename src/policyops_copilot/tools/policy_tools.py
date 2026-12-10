"""@tool search_policies(query: str, top_k: int = 3) -> list of chunks.

Wraps core.retriever. Returns chunks with doc, section, chunk_id and text.
Returns an empty list (not an exception) when nothing relevant is found.
"""
