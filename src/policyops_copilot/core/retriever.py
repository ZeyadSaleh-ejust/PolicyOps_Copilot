"""Keyword retrieval over policy chunks with BM25 (rank_bm25.BM25Okapi).

BM25 scores a chunk higher when it contains the query's words often, weighs rare words more
than common ones (IDF), and does not reward long chunks just for being long.
Chunks with score 0 share no word with the query and are dropped, so "nothing relevant"
comes back as an empty list instead of three random chunks.
"""

import re
from functools import lru_cache

from rank_bm25 import BM25Okapi

from policyops_copilot.config import POLICIES_DIR
from policyops_copilot.core.chunker import Chunk, load_chunks

# Question words and fillers that would otherwise match almost every chunk.
STOPWORDS = frozenset(
    "a an and are as at be by can could do does for from has have how i if in is it its "
    "may must not of on or our should that the their them they this to under we what when "
    "where which who whom why will with would".split()
)


def tokenize(text: str) -> list[str]:
    """Lowercase, split on non-alphanumerics, drop stopwords, strip a plural "s".

    "prod-logs" -> ["prod", "log"]; "Contractors" -> ["contractor"]. The same function is
    applied to chunks and queries, so both sides are normalised identically.
    """
    tokens = []
    for token in re.findall(r"[a-z0-9]+", text.lower()):
        if token in STOPWORDS:
            continue
        if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
            token = token[:-1]  # crude plural stemming; keeps "access", "class"
        tokens.append(token)
    return tokens


class PolicyIndex:
    """BM25 index over a fixed list of chunks."""

    def __init__(self, chunks: list[Chunk]) -> None:
        if not chunks:
            raise ValueError("No policy chunks to index: is the policies folder empty?")
        self.chunks = chunks
        # Index title + heading + body, so words in headings ("Contractor Access") count too.
        corpus = [tokenize(f"{c['doc']} {c['section']} {c['text']}") for c in chunks]
        self._bm25 = BM25Okapi(corpus)

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        """Return up to top_k chunks (with a "score" key), best first; [] if none match."""
        tokens = tokenize(query)
        if not tokens or top_k < 1:
            return []
        scores = self._bm25.get_scores(tokens)
        ranked = sorted(zip(scores, self.chunks), key=lambda pair: pair[0], reverse=True)
        return [{**chunk, "score": round(float(score), 3)} for score, chunk in ranked[:top_k] if score > 0]


@lru_cache(maxsize=1)
def get_index() -> PolicyIndex:
    """Build the index from data/policies on first use, then reuse it."""
    return PolicyIndex(load_chunks(POLICIES_DIR))
