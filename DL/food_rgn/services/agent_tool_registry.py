"""
Database tool registry for agent chat.
The model receives this catalog, selects tools, and the backend executes them safely.
"""
from __future__ import annotations

import time
from typing import Any, Callable


ToolHandler = Callable[[str, dict[str, Any]], Any]


def _clamp_int(value: Any, default: int, min_value: int, max_value: int) -> int:
    try:
        out = int(value)
    except (TypeError, ValueError):
        return default
    return max(min_value, min(max_value, out))


def _clamp_float(value: Any, default: float, min_value: float, max_value: float) -> float:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return default
    return max(min_value, min(max_value, out))


def _trim_text(value: Any, max_len: int = 280) -> str:
    return str(value or "").strip()[:max_len]


class AgentToolRegistry:
    def __init__(self):
        self._handlers: dict[str, ToolHandler] = {
            "query_user_profile": self._query_user_profile,
            "query_recent_chat_logs": self._query_recent_chat_logs,
            "query_recent_food_events": self._query_recent_food_events,
            "query_recent_daily_summaries": self._query_recent_daily_summaries,
            "query_today_intake_records": self._query_today_intake_records,
            "query_today_body_signals": self._query_today_body_signals,
            "search_dishes": self._search_dishes,
            "search_knowledge_chunks": self._search_knowledge_chunks,
        }

    def list_tools(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "query_user_profile",
                "description": "Get current user's profile basics and core tags.",
                "arguments": {},
            },
            {
                "name": "query_recent_chat_logs",
                "description": "Get recent nutrition chat context.",
                "arguments": {"limit": "int, default 6, range 1-12"},
            },
            {
                "name": "query_recent_food_events",
                "description": "Get recent food events (meal type, calories, sodium, allergens).",
                "arguments": {
                    "days": "int, default 7, range 1-14",
                    "limit": "int, default 8, range 1-20",
                },
            },
            {
                "name": "query_recent_daily_summaries",
                "description": "Get recent daily health summaries (risk flags and calories).",
                "arguments": {
                    "days": "int, default 7, range 1-14",
                    "limit": "int, default 7, range 1-14",
                },
            },
            {
                "name": "query_today_intake_records",
                "description": "Get today's intake records.",
                "arguments": {"limit": "int, default 12, range 1-30"},
            },
            {
                "name": "query_today_body_signals",
                "description": "Get today's body signals (hunger/stress/fatigue etc).",
                "arguments": {"limit": "int, default 8, range 1-20"},
            },
            {
                "name": "search_dishes",
                "description": "Search dishes by name keyword and optional calorie upper bound.",
                "arguments": {
                    "keyword": "string, optional",
                    "maxCaloriesPer100g": "float, optional",
                    "limit": "int, default 8, range 1-20",
                },
            },
            {
                "name": "search_knowledge_chunks",
                "description": "Search health guideline chunks from database knowledge base.",
                "arguments": {
                    "query": "string, required for this tool",
                    "limit": "int, default 6, range 1-12",
                },
            },
        ]

    def execute_calls(
        self,
        user_id: str,
        tool_calls: list[dict[str, Any]] | None,
        max_calls: int = 4,
    ) -> list[dict[str, Any]]:
        calls = tool_calls if isinstance(tool_calls, list) else []
        outputs: list[dict[str, Any]] = []
        for raw in calls[: max(1, max_calls)]:
            if not isinstance(raw, dict):
                continue
            name = _trim_text(raw.get("name"), 80)
            args = raw.get("arguments")
            arguments = args if isinstance(args, dict) else {}
            reason = _trim_text(raw.get("reason"), 300)
            started = time.time()
            handler = self._handlers.get(name)
            if handler is None:
                outputs.append(
                    {
                        "name": name or "unknown_tool",
                        "arguments": arguments,
                        "reason": reason,
                        "ok": False,
                        "error": "unknown_tool",
                        "rowCount": 0,
                        "data": [],
                        "latencyMs": int((time.time() - started) * 1000),
                    }
                )
                continue
            try:
                data = handler(user_id, arguments)
                row_count = self._row_count(data)
                outputs.append(
                    {
                        "name": name,
                        "arguments": arguments,
                        "reason": reason,
                        "ok": True,
                        "error": "",
                        "rowCount": row_count,
                        "data": data,
                        "latencyMs": int((time.time() - started) * 1000),
                    }
                )
            except Exception as exc:
                outputs.append(
                    {
                        "name": name,
                        "arguments": arguments,
                        "reason": reason,
                        "ok": False,
                        "error": _trim_text(exc, 200),
                        "rowCount": 0,
                        "data": [],
                        "latencyMs": int((time.time() - started) * 1000),
                    }
                )
        return outputs

    @staticmethod
    def _row_count(data: Any) -> int:
        if isinstance(data, list):
            return len(data)
        if isinstance(data, dict):
            return 1 if data else 0
        return 0

    @staticmethod
    def _query_user_profile(user_id: str, _args: dict[str, Any]) -> dict[str, Any]:
        from database.user_profile_dao import get_user_profile_from_db

        profile = get_user_profile_from_db(user_id) or {}
        if not profile:
            return {}
        base = profile.get("基础信息", {}) if isinstance(profile.get("基础信息"), dict) else {}
        return {
            "基础信息": {
                "用户ID": base.get("用户ID"),
                "性别": base.get("性别"),
                "年龄": base.get("年龄"),
                "BMI": base.get("BMI"),
                "身高(cm)": base.get("身高(cm)"),
                "体重(kg)": base.get("体重(kg)"),
            },
            "核心标签": profile.get("核心标签", {}),
        }

    @staticmethod
    def _query_recent_chat_logs(user_id: str, args: dict[str, Any]) -> list[dict[str, Any]]:
        from database.agent_log_dao import get_recent_chat_logs

        limit = _clamp_int(args.get("limit"), default=6, min_value=1, max_value=12)
        rows = get_recent_chat_logs(user_id, limit=limit)
        out: list[dict[str, Any]] = []
        for row in rows[:limit]:
            out.append(
                {
                    "sessionId": row.get("session_id"),
                    "queryText": _trim_text(row.get("query_text"), 280),
                    "answerText": _trim_text(row.get("answer_text"), 320),
                    "createdAt": str(row.get("created_at") or ""),
                }
            )
        return out

    @staticmethod
    def _query_recent_food_events(user_id: str, args: dict[str, Any]) -> list[dict[str, Any]]:
        from database.agent_context_dao import get_recent_food_events

        days = _clamp_int(args.get("days"), default=7, min_value=1, max_value=14)
        limit = _clamp_int(args.get("limit"), default=8, min_value=1, max_value=20)
        rows = get_recent_food_events(user_id, days=days)
        out: list[dict[str, Any]] = []
        for row in rows[:limit]:
            out.append(
                {
                    "eventTime": str(row.get("event_time") or ""),
                    "mealType": row.get("meal_type"),
                    "recognizedName": row.get("recognized_name"),
                    "calories": float(row.get("calories") or 0),
                    "sodiumMg": float(row.get("sodium_mg") or 0),
                    "allergenFlags": _trim_text(row.get("allergen_flags"), 200),
                }
            )
        return out

    @staticmethod
    def _query_recent_daily_summaries(user_id: str, args: dict[str, Any]) -> list[dict[str, Any]]:
        from database.agent_context_dao import get_recent_daily_summaries

        days = _clamp_int(args.get("days"), default=7, min_value=1, max_value=14)
        limit = _clamp_int(args.get("limit"), default=7, min_value=1, max_value=14)
        rows = get_recent_daily_summaries(user_id, days=days)
        out: list[dict[str, Any]] = []
        for row in rows[:limit]:
            out.append(
                {
                    "summaryDate": str(row.get("summary_date") or ""),
                    "totalCalories": float(row.get("total_calories") or 0),
                    "riskFlags": _trim_text(row.get("risk_flags"), 200),
                    "summaryText": _trim_text(row.get("summary_text"), 320),
                }
            )
        return out

    @staticmethod
    def _query_today_intake_records(user_id: str, args: dict[str, Any]) -> list[dict[str, Any]]:
        from database.agent_context_dao import get_today_intake

        limit = _clamp_int(args.get("limit"), default=12, min_value=1, max_value=30)
        rows = get_today_intake(user_id)
        out: list[dict[str, Any]] = []
        for row in rows[:limit]:
            out.append(
                {
                    "foodName": row.get("food_name"),
                    "calorie": float(row.get("calorie") or 0),
                    "createTime": str(row.get("create_time") or ""),
                }
            )
        return out

    @staticmethod
    def _query_today_body_signals(user_id: str, args: dict[str, Any]) -> list[dict[str, Any]]:
        from database.agent_context_dao import get_today_body_signals

        limit = _clamp_int(args.get("limit"), default=8, min_value=1, max_value=20)
        rows = get_today_body_signals(user_id)
        out: list[dict[str, Any]] = []
        for row in rows[:limit]:
            out.append(
                {
                    "signalType": row.get("signal_type"),
                    "signalValue": row.get("signal_value"),
                    "intensity": int(row.get("intensity") or 0),
                    "note": _trim_text(row.get("note"), 220),
                    "observedAt": str(row.get("observed_at") or ""),
                }
            )
        return out

    @staticmethod
    def _search_dishes(_user_id: str, args: dict[str, Any]) -> list[dict[str, Any]]:
        from database.db_connection import get_db_connection

        keyword = _trim_text(args.get("keyword"), 80)
        max_cal = _clamp_float(args.get("maxCaloriesPer100g"), default=0.0, min_value=0.0, max_value=2000.0)
        limit = _clamp_int(args.get("limit"), default=8, min_value=1, max_value=20)
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                sql = """
                    SELECT dish_id, dish_name, calories_per_100g
                    FROM dishes
                    WHERE (%s = '' OR dish_name LIKE %s)
                      AND (%s <= 0 OR calories_per_100g <= %s)
                    ORDER BY calories_per_100g ASC, dish_id ASC
                    LIMIT %s
                """
                keyword_like = f"%{keyword}%"
                cursor.execute(sql, (keyword, keyword_like, max_cal, max_cal, limit))
                rows = cursor.fetchall()
        out: list[dict[str, Any]] = []
        for row in rows[:limit]:
            out.append(
                {
                    "dishId": row.get("dish_id"),
                    "dishName": row.get("dish_name"),
                    "caloriesPer100g": float(row.get("calories_per_100g") or 0),
                }
            )
        return out

    @staticmethod
    def _search_knowledge_chunks(_user_id: str, args: dict[str, Any]) -> list[dict[str, Any]]:
        from database.agent_rag_dao import search_knowledge_chunks

        query = _trim_text(args.get("query"), 200)
        if not query:
            return []
        limit = _clamp_int(args.get("limit"), default=6, min_value=1, max_value=12)
        rows = search_knowledge_chunks(query, limit=limit)
        out: list[dict[str, Any]] = []
        for row in rows[:limit]:
            out.append(
                {
                    "sourceId": row.get("source_id"),
                    "title": row.get("title"),
                    "chunkTitle": row.get("chunk_title"),
                    "snippet": _trim_text(row.get("chunk_text"), 320),
                    "score": float(row.get("ft_score") or 0),
                }
            )
        return out
