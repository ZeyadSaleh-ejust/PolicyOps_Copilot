"""BM25 index over policy chunks.

Plan: build the index once (cached), search(query, top_k) returns the best chunks
with their score, and drops zero-score chunks so "nothing relevant" is an empty list.
"""
