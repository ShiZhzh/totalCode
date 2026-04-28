"""
RAG data access (MySQL hybrid retrieval sources).
"""
from __future__ import annotations

from typing import Any

from database.db_connection import get_db_connection


def search_knowledge_chunks(query: str, limit: int = 12) -> list[dict[str, Any]]:
    """
    Primary path: FULLTEXT query over chunk fields.
    Fallback path: LIKE over chunk and title fields.
    """
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            try:
                sql = """
                    SELECT
                        c.chunk_id, c.chunk_index, c.chunk_title, c.chunk_text, c.keywords,
                        k.knowledge_id, k.source_type, k.source_id, k.title, k.tags,
                        MATCH(c.chunk_title, c.chunk_text, c.keywords) AGAINST (%s IN NATURAL LANGUAGE MODE) AS ft_score
                    FROM agent_knowledge_chunk c
                    JOIN agent_knowledge k ON c.knowledge_id = k.knowledge_id
                    WHERE MATCH(c.chunk_title, c.chunk_text, c.keywords) AGAINST (%s IN NATURAL LANGUAGE MODE)
                    ORDER BY ft_score DESC, c.chunk_id DESC
                    LIMIT %s
                """
                cursor.execute(sql, (query, query, limit))
                rows = cursor.fetchall()
                for row in rows:
                    row["ft_score"] = float(row.get("ft_score") or 0.0)
                return rows
            except Exception:
                # FULLTEXT may be unavailable in some deployments. Fallback to LIKE retrieval.
                sql = """
                    SELECT
                        c.chunk_id, c.chunk_index, c.chunk_title, c.chunk_text, c.keywords,
                        k.knowledge_id, k.source_type, k.source_id, k.title, k.tags,
                        0.0 AS ft_score
                    FROM agent_knowledge_chunk c
                    JOIN agent_knowledge k ON c.knowledge_id = k.knowledge_id
                    WHERE c.chunk_title LIKE %s
                       OR c.chunk_text LIKE %s
                       OR c.keywords LIKE %s
                       OR k.title LIKE %s
                       OR k.tags LIKE %s
                    ORDER BY c.chunk_id DESC
                    LIMIT %s
                """
                like_q = f"%{query}%"
                cursor.execute(sql, (like_q, like_q, like_q, like_q, like_q, limit))
                rows = cursor.fetchall()
                for row in rows:
                    row["ft_score"] = 0.0
                return rows

