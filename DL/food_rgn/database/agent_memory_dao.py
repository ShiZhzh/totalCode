"""
Agent memory data access.
"""
from typing import Any

from database.db_connection import get_db_connection


def get_user_long_term_memory(user_id: str, limit: int = 100) -> list[dict[str, Any]]:
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT memory_id, user_id, memory_key, memory_value, confidence, last_used, created_at, updated_at
                FROM agent_memory
                WHERE user_id = %s
                ORDER BY confidence DESC, updated_at DESC
                LIMIT %s
            """
            cursor.execute(sql, (user_id, limit))
            return cursor.fetchall()


def upsert_user_long_term_memory(
    user_id: str,
    memory_key: str,
    memory_value: str,
    confidence: float = 0.5,
) -> int:
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO agent_memory (user_id, memory_key, memory_value, confidence, last_used)
                VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)
                ON DUPLICATE KEY UPDATE
                    memory_value = VALUES(memory_value),
                    confidence = VALUES(confidence),
                    last_used = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
            """
            return cursor.execute(sql, (user_id, memory_key, memory_value, confidence))

