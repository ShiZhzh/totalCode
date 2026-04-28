"""
Menu item mapping DAO for normalized dish lookup.
"""
from __future__ import annotations

from typing import Any

from database.db_connection import get_db_connection


def lookup_menu_item(normalized_name: str) -> dict[str, Any] | None:
    """
    Fuzzy lookup for a menu item against dish DB with allergens.
    """
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql_exact = """
                SELECT dish_id, dish_name, calories_per_100g
                FROM dishes
                WHERE dish_name = %s
                LIMIT 1
            """
            cursor.execute(sql_exact, (normalized_name,))
            dish = cursor.fetchone()

            if not dish:
                sql_like = """
                    SELECT dish_id, dish_name, calories_per_100g
                    FROM dishes
                    WHERE dish_name LIKE %s
                    LIMIT 1
                """
                cursor.execute(sql_like, (f"%{normalized_name}%",))
                dish = cursor.fetchone()

            if not dish:
                sql_reverse_like = """
                    SELECT dish_id, dish_name, calories_per_100g
                    FROM dishes
                    WHERE %s LIKE CONCAT('%%', dish_name, '%%')
                    LIMIT 1
                """
                cursor.execute(sql_reverse_like, (normalized_name,))
                dish = cursor.fetchone()

            if not dish:
                return None

            sql_allergen = """
                SELECT a.allergen_name
                FROM dish_allergens da
                JOIN allergens a ON da.allergen_id = a.allergen_id
                WHERE da.dish_id = %s
            """
            cursor.execute(sql_allergen, (dish["dish_id"],))
            allergens = [row["allergen_name"] for row in cursor.fetchall()]

            return {
                "dishId": dish["dish_id"],
                "dishName": dish["dish_name"],
                "caloriesPer100g": float(dish["calories_per_100g"]),
                "allergens": allergens,
            }

