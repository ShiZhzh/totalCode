"""
Three-layer memory builder:
- long-term feature memory
- weekly trend memory (>= 7 days)
- daily detail memory
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any


class AgentMemoryService:
    def build_memory_context(self, user_id: str, target_date: str | None = None) -> dict[str, Any]:
        from database.agent_memory_dao import get_user_long_term_memory
        from database.user_profile_dao import get_user_profile_from_db

        target_date = target_date or datetime.now().strftime("%Y-%m-%d")
        user_profile = get_user_profile_from_db(user_id) or {}

        long_term_rows = get_user_long_term_memory(user_id, limit=100)
        long_term_memory = [
            {
                "key": row.get("memory_key"),
                "value": row.get("memory_value"),
                "confidence": float(row.get("confidence") or 0.0),
                "updatedAt": str(row.get("updated_at")),
            }
            for row in long_term_rows
        ]

        weekly_memory = self._build_weekly_memory(user_id, target_date)
        daily_memory = self._build_daily_memory(user_id, target_date)

        return {
            "userProfile": user_profile,
            "longTermMemory": long_term_memory,
            "weeklyMemory": weekly_memory,
            "dailyMemory": daily_memory,
        }

    def _build_weekly_memory(self, user_id: str, target_date: str) -> dict[str, Any]:
        from database.agent_context_dao import (
            get_recent_daily_summaries,
            get_recent_food_events,
            get_recent_weight_records,
        )

        summaries = get_recent_daily_summaries(user_id, days=7, end_date=target_date)
        food_events = get_recent_food_events(user_id, days=7, end_date=target_date)
        weights = get_recent_weight_records(user_id, days=7, end_date=target_date)

        calories_from_summary = [float(s.get("total_calories") or 0) for s in summaries]
        avg_calories = round(sum(calories_from_summary) / len(calories_from_summary), 1) if calories_from_summary else 0.0

        risk_flags: list[str] = []
        for row in summaries:
            raw_flags = str(row.get("risk_flags") or "")
            for flag in [x.strip() for x in raw_flags.split(",") if x.strip()]:
                risk_flags.append(flag)
        top_risks = [key for key, _ in Counter(risk_flags).most_common(5)]

        allergen_flags: list[str] = []
        for row in food_events:
            raw = str(row.get("allergen_flags") or "")
            for flag in [x.strip() for x in raw.split(",") if x.strip()]:
                allergen_flags.append(flag)
        top_allergens = [key for key, _ in Counter(allergen_flags).most_common(5)]

        sodium_values = [float(row.get("sodium_mg") or 0) for row in food_events]
        avg_sodium_event = round(sum(sodium_values) / len(sodium_values), 1) if sodium_values else 0.0

        weight_change = 0.0
        if len(weights) >= 2:
            weight_change = round(float(weights[-1]["weight"]) - float(weights[0]["weight"]), 1)

        return {
            "windowDays": 7,
            "summaryCount": len(summaries),
            "eventCount": len(food_events),
            "avgCaloriesPerDay": avg_calories,
            "avgEventSodiumMg": avg_sodium_event,
            "weightChangeKg": weight_change,
            "topRiskFlags": top_risks,
            "topAllergenHits": top_allergens,
            "dailySummaries": summaries,
        }

    def _build_daily_memory(self, user_id: str, target_date: str) -> dict[str, Any]:
        from database.agent_context_dao import (
            get_today_body_signals,
            get_today_food_events,
            get_today_intake,
            get_today_schedules,
        )
        from database.agent_log_dao import get_recent_chat_logs

        today_events = get_today_food_events(user_id, target_date=target_date)
        today_signals = get_today_body_signals(user_id, target_date=target_date)
        today_intake = get_today_intake(user_id, target_date=target_date)
        today_schedules = get_today_schedules(user_id, target_date=target_date)
        recent_chats = get_recent_chat_logs(user_id, limit=6)

        total_today_calorie = round(sum(float(item.get("calorie") or 0) for item in today_intake), 1)
        meal_types = Counter(str(item.get("meal_type") or "unknown") for item in today_events)

        return {
            "date": target_date,
            "todayIntakeCalories": total_today_calorie,
            "mealTypeCounts": dict(meal_types),
            "foodEvents": today_events,
            "bodySignals": today_signals,
            "intakeRecords": today_intake,
            "schedules": today_schedules,
            "recentChatContext": recent_chats,
        }
