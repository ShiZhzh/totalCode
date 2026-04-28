"""
Hybrid retrieval service (MySQL only).
"""
from __future__ import annotations

from collections import Counter
from typing import Any


def _tokenize(text: str) -> list[str]:
    separators = " ,.;:!?/\\|+-_=()[]{}<>\n\t"
    normalized = text
    for sep in separators:
        normalized = normalized.replace(sep, " ")
    return [t.strip().lower() for t in normalized.split(" ") if t.strip()]


class HybridRAGService:
    def __init__(self, search_fn=None):
        self.search_fn = search_fn

    def retrieve(self, query: str, top_k: int = 8) -> list[dict[str, Any]]:
        if not query.strip():
            return []
        search_fn = self.search_fn
        if search_fn is None:
            from database.agent_rag_dao import search_knowledge_chunks

            search_fn = search_knowledge_chunks

        rows = search_fn(query, limit=max(top_k * 3, 12))
        if not rows:
            return []

        query_tokens = Counter(_tokenize(query))
        rescored: list[dict[str, Any]] = []
        for row in rows:
            chunk_text = f"{row.get('chunk_title', '')} {row.get('chunk_text', '')} {row.get('keywords', '')} {row.get('tags', '')}"
            token_hits = sum((Counter(_tokenize(chunk_text)) & query_tokens).values())
            ft_score = float(row.get("ft_score") or 0.0)
            score = (0.7 * ft_score) + (0.3 * float(token_hits))
            rescored.append(
                {
                    "chunkId": row.get("chunk_id"),
                    "sourceType": row.get("source_type"),
                    "sourceId": row.get("source_id"),
                    "title": row.get("title"),
                    "chunkTitle": row.get("chunk_title"),
                    "snippet": str(row.get("chunk_text") or "")[:350],
                    "keywords": row.get("keywords") or "",
                    "tags": row.get("tags") or "",
                    "score": round(score, 4),
                }
            )
        rescored.sort(key=lambda x: x["score"], reverse=True)
        return rescored[:top_k]
