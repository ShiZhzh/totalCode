"""
Agent logs and recommendation closure data access.
"""
from __future__ import annotations

import json
from typing import Any

from database.db_connection import get_db_connection


def _to_json_text(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def log_tool_call(
    user_id: str,
    session_id: str,
    tool_name: str,
    tool_input: Any,
    tool_output: Any,
    status: str = "success",
    latency_ms: int = 0,
) -> int:
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO agent_tool_calls
                (user_id, session_id, tool_name, tool_input_json, tool_output_json, status, latency_ms)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(
                sql,
                (
                    user_id,
                    session_id,
                    tool_name,
                    _to_json_text(tool_input),
                    _to_json_text(tool_output),
                    status,
                    latency_ms,
                ),
            )
            return int(cursor.lastrowid)


def log_chat(
    user_id: str,
    session_id: str,
    query_text: str,
    tools_used: list[str],
    sources: list[str],
    answer_text: str,
    cost: float = 0.0,
) -> int:
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO agent_chat_log
                (user_id, session_id, query_text, tools_used, sources, answer_text, cost)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(
                sql,
                (
                    user_id,
                    session_id,
                    query_text,
                    _to_json_text(tools_used),
                    _to_json_text(sources),
                    answer_text,
                    cost,
                ),
            )
            return int(cursor.lastrowid)


def get_recent_chat_logs(user_id: str, limit: int = 6) -> list[dict[str, Any]]:
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT log_id, session_id, query_text, tools_used, sources, answer_text, cost, created_at
                FROM agent_chat_log
                WHERE user_id = %s
                ORDER BY created_at DESC
                LIMIT %s
            """
            cursor.execute(sql, (user_id, limit))
            return cursor.fetchall()


def log_recommendation(
    user_id: str,
    scene_type: str,
    recommendation_text: str,
    risk_level: str = "low",
    related_event_id: int | None = None,
    reason_json: Any | None = None,
) -> int:
    reason_payload = reason_json if reason_json is not None else {}
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO agent_recommendations
                (user_id, scene_type, related_event_id, risk_level, recommendation_text, reason_json)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            cursor.execute(
                sql,
                (
                    user_id,
                    scene_type,
                    related_event_id,
                    risk_level,
                    recommendation_text,
                    _to_json_text(reason_payload),
                ),
            )
            return int(cursor.lastrowid)

