"""
Mini RAG vector store.

Production note: this would be pgvector / OpenSearch / Pinecone with real
embedding vectors from an embedding model. Here we simulate "search by
meaning" using TF-IDF cosine similarity so the RAG *pattern* (retrieve
relevant rule text, ground the LLM's answer in it) is fully demonstrated
without needing an external embeddings API.
"""
import json
import math
from collections import Counter
from typing import List
import config
from models import RuleMatch


def _tokenize(text: str) -> List[str]:
    return [t.lower().strip(".,:;()'\"") for t in text.split() if t.strip(".,:;()'\"")]


class VectorStore:
    def __init__(self, rules_path: str = config.RULES_FILE):
        with open(rules_path, "r") as f:
            self.rules = json.load(f)
        self._doc_tokens = [_tokenize(r["text"]) for r in self.rules]
        self._vocab = set(t for doc in self._doc_tokens for t in doc)
        self._idf = self._compute_idf()

    def _compute_idf(self):
        n_docs = len(self._doc_tokens)
        idf = {}
        for term in self._vocab:
            df = sum(1 for doc in self._doc_tokens if term in doc)
            idf[term] = math.log((n_docs + 1) / (df + 1)) + 1
        return idf

    def _tfidf_vector(self, tokens: List[str]) -> Counter:
        tf = Counter(tokens)
        return Counter({t: tf[t] * self._idf.get(t, 1.0) for t in tf})

    @staticmethod
    def _cosine_sim(v1: Counter, v2: Counter) -> float:
        common = set(v1) & set(v2)
        dot = sum(v1[t] * v2[t] for t in common)
        norm1 = math.sqrt(sum(v ** 2 for v in v1.values())) or 1e-9
        norm2 = math.sqrt(sum(v ** 2 for v in v2.values())) or 1e-9
        return dot / (norm1 * norm2)

    def search(self, query: str, top_k: int = config.TOP_K_RULES,
               dispute_type_filter: str = None) -> List[RuleMatch]:
        """Retrieve the top_k most relevant rules for a natural-language query.
        Optionally pre-filter by dispute_type (production would do this via
        metadata filtering in the vector DB, e.g. a `WHERE` clause alongside
        the similarity search)."""
        q_vec = self._tfidf_vector(_tokenize(query))

        candidates = list(enumerate(self.rules))
        if dispute_type_filter:
            candidates = [(i, r) for i, r in candidates
                          if r["dispute_type"] == dispute_type_filter]

        scored = []
        for i, rule in candidates:
            doc_vec = self._tfidf_vector(self._doc_tokens[i])
            score = self._cosine_sim(q_vec, doc_vec)
            scored.append((score, rule))

        scored.sort(key=lambda x: x[0], reverse=True)
        results = []
        for score, rule in scored[:top_k]:
            results.append(RuleMatch(
                rule_id=rule["rule_id"],
                rule_text=rule["text"],
                relevance_score=round(score, 4),
            ))
        return results
