"""
菜品数据访问对象
"""
from database.db_connection import get_db_connection


def get_dish_info_from_db(dish_name):
    """从数据库获取菜品信息（含过敏原），支持模糊匹配"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            # 策略1: 精确匹配
            sql = """
                SELECT d.dish_id, d.dish_name, d.calories_per_100g
                FROM dishes d
                WHERE d.dish_name = %s
                LIMIT 1
            """
            cursor.execute(sql, (dish_name,))
            dish = cursor.fetchone()
            
            # 策略2: 包含匹配（YOLO识别的名称可能包含在数据库名称中）
            if not dish:
                sql = """
                    SELECT d.dish_id, d.dish_name, d.calories_per_100g
                    FROM dishes d
                    WHERE d.dish_name LIKE %s
                    LIMIT 1
                """
                cursor.execute(sql, (f'%{dish_name}%',))
                dish = cursor.fetchone()
            
            # 策略3: 被包含匹配（数据库名称可能包含在YOLO识别的名称中）
            if not dish:
                sql = """
                    SELECT d.dish_id, d.dish_name, d.calories_per_100g
                    FROM dishes d
                    WHERE %s LIKE CONCAT('%%', d.dish_name, '%%')
                    LIMIT 1
                """
                cursor.execute(sql, (dish_name,))
                dish = cursor.fetchone()
            
            if not dish:
                return None
            
            # 查询过敏原
            sql_allergens = """
                SELECT a.allergen_name
                FROM dish_allergens da
                JOIN allergens a ON da.allergen_id = a.allergen_id
                WHERE da.dish_id = %s
            """
            cursor.execute(sql_allergens, (dish['dish_id'],))
            allergens = cursor.fetchall()
            
            allergen_list = [a['allergen_name'] for a in allergens] if allergens else ['无']
            
            return {
                'dish_name': dish['dish_name'],
                'calorie': f"{dish['calories_per_100g']} kcal/100g",
                'allergens': '、'.join(allergen_list)
            }


def get_all_dish_names():
    """获取所有菜品名称"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT dish_name FROM dishes")
            result = cursor.fetchall()
            return [row['dish_name'] for row in result]
