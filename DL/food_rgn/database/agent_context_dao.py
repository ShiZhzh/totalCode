"""
Agent context data access for weekly and daily memory.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any

from database.db_connection import get_db_connection


def _as_date(value: date | str | None) -> str:
    if value is None:
        return datetime.now().strftime("%Y-%m-%d")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    return str(value)


def get_recent_daily_summaries(user_id: str, days: int = 7, end_date: date | str | None = None) -> list[dict[str, Any]]:
    end_date_str = _as_date(end_date)
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT summary_date, total_calories, protein_g, carb_g, fat_g, water_ml,
                       exercise_minutes, sleep_hours, risk_flags, summary_text, created_at, updated_at
                FROM user_health_daily_summary
                WHERE user_id = %s
                  AND summary_date BETWEEN DATE_SUB(%s, INTERVAL %s DAY) AND %s
                ORDER BY summary_date DESC
            """
            cursor.execute(sql, (user_id, end_date_str, max(days - 1, 0), end_date_str))
            return cursor.fetchall()


def get_recent_food_events(user_id: str, days: int = 7, end_date: date | str | None = None) -> list[dict[str, Any]]:
    end_date_str = _as_date(end_date)
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT event_id, source_type, meal_type, recognized_name, normalized_dish_id,
                       portion_grams, calories, protein_g, fat_g, carb_g, fiber_g, sodium_mg,
                       glycemic_load_level, allergen_flags, confidence, advice_text, event_time
                FROM user_food_events
                WHERE user_id = %s
                  AND DATE(event_time) BETWEEN DATE_SUB(%s, INTERVAL %s DAY) AND %s
                ORDER BY event_time DESC
            """
            cursor.execute(sql, (user_id, end_date_str, max(days - 1, 0), end_date_str))
            return cursor.fetchall()


def get_today_food_events(user_id: str, target_date: date | str | None = None) -> list[dict[str, Any]]:
    target_date_str = _as_date(target_date)
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT event_id, source_type, meal_type, recognized_name, calories, protein_g, fat_g, carb_g,
                       sodium_mg, allergen_flags, advice_text, event_time
                FROM user_food_events
                WHERE user_id = %s AND DATE(event_time) = %s
                ORDER BY event_time DESC
            """
            cursor.execute(sql, (user_id, target_date_str))
            return cursor.fetchall()


def get_today_body_signals(user_id: str, target_date: date | str | None = None) -> list[dict[str, Any]]:
    target_date_str = _as_date(target_date)
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT signal_id, signal_type, signal_value, intensity, source_type, note, observed_at
                FROM user_body_signals
                WHERE user_id = %s AND DATE(observed_at) = %s
                ORDER BY observed_at DESC
            """
            cursor.execute(sql, (user_id, target_date_str))
            return cursor.fetchall()


def get_today_intake(user_id: str, target_date: date | str | None = None) -> list[dict[str, Any]]:
    target_date_str = _as_date(target_date)
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT record_id, external_record_id, food_name, calorie, create_time
                FROM user_intake_records
                WHERE user_id = %s AND record_date = %s
                ORDER BY create_time DESC
            """
            cursor.execute(sql, (user_id, target_date_str))
            return cursor.fetchall()


def get_recent_weight_records(user_id: str, days: int = 7, end_date: date | str | None = None) -> list[dict[str, Any]]:
    end_date_str = _as_date(end_date)
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT record_date, weight, create_time, update_time
                FROM user_weight_records
                WHERE user_id = %s
                  AND record_date BETWEEN DATE_SUB(%s, INTERVAL %s DAY) AND %s
                ORDER BY record_date ASC
            """
            cursor.execute(sql, (user_id, end_date_str, max(days - 1, 0), end_date_str))
            return cursor.fetchall()


def get_today_schedules(user_id: str, target_date: date | str | None = None) -> list[dict[str, Any]]:
    target_date_str = _as_date(target_date)
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT schedule_id, schedule_datetime, schedule_content, is_completed, create_time, update_time
                FROM user_schedules
                WHERE user_id = %s AND DATE(schedule_datetime) = %s
                ORDER BY schedule_datetime ASC
            """
            cursor.execute(sql, (user_id, target_date_str))
            return cursor.fetchall()


def add_food_event(
    user_id: str,
    source_type: str,
    meal_type: str,
    recognized_name: str,
    calories: float,
    event_time: datetime,
    normalized_dish_id: int | None = None,
    confidence: float = 0.8,
    allergen_flags: str = "",
    advice_text: str = "",
) -> int:
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO user_food_events (
                    user_id, source_type, meal_type, recognized_name, normalized_dish_id, calories,
                    confidence, allergen_flags, advice_text, event_time
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(
                sql,
                (
                    user_id,
                    source_type,
                    meal_type,
                    recognized_name,
                    normalized_dish_id,
                    calories,
                    confidence,
                    allergen_flags,
                    advice_text,
                    event_time,
                ),
            )
            return int(cursor.lastrowid)

