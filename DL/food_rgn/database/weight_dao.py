"""
用户体重记录数据访问对象
"""
from datetime import datetime, timedelta
from database.db_connection import get_db_connection


def add_weight_record(user_id, record_date, weight):
    """添加或更新体重记录（同一天只能有一条记录）"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO user_weight_records (user_id, record_date, weight)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE weight = %s, update_time = CURRENT_TIMESTAMP
            """
            cursor.execute(sql, (user_id, record_date, weight, weight))
            return cursor.lastrowid or cursor.rowcount


def get_weight_record_by_date(user_id, record_date):
    """获取指定日期的体重记录"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT weight_id, user_id, record_date, weight, 
                       DATE_FORMAT(create_time, '%%Y-%%m-%%d %%H:%%i:%%s') as create_time,
                       DATE_FORMAT(update_time, '%%Y-%%m-%%d %%H:%%i:%%s') as update_time
                FROM user_weight_records
                WHERE user_id = %s AND record_date = %s
            """
            cursor.execute(sql, (user_id, record_date))
            return cursor.fetchone()


def get_weight_history(user_id, days=7):
    """获取用户近N天的体重历史记录"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT record_date, weight
                FROM user_weight_records
                WHERE user_id = %s 
                  AND record_date >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
                ORDER BY record_date ASC
            """
            cursor.execute(sql, (user_id, days))
            return cursor.fetchall()


def get_weight_range(user_id, start_date, end_date):
    """获取指定日期范围的体重记录"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT record_date, weight,
                       DATE_FORMAT(create_time, '%%Y-%%m-%%d %%H:%%i:%%s') as create_time
                FROM user_weight_records
                WHERE user_id = %s 
                  AND record_date BETWEEN %s AND %s
                ORDER BY record_date ASC
            """
            cursor.execute(sql, (user_id, start_date, end_date))
            return cursor.fetchall()


def delete_weight_record(user_id, record_date):
    """删除指定日期的体重记录"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = "DELETE FROM user_weight_records WHERE user_id = %s AND record_date = %s"
            affected_rows = cursor.execute(sql, (user_id, record_date))
            return affected_rows


def get_latest_weight(user_id):
    """获取用户最新的体重记录"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT record_date, weight
                FROM user_weight_records
                WHERE user_id = %s
                ORDER BY record_date DESC
                LIMIT 1
            """
            cursor.execute(sql, (user_id,))
            return cursor.fetchone()


def get_weight_statistics(user_id, days=30):
    """获取体重统计数据（最大、最小、平均、变化趋势）"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT 
                    COUNT(*) as record_count,
                    MIN(weight) as min_weight,
                    MAX(weight) as max_weight,
                    AVG(weight) as avg_weight,
                    (SELECT weight FROM user_weight_records 
                     WHERE user_id = %s ORDER BY record_date DESC LIMIT 1) as latest_weight,
                    (SELECT weight FROM user_weight_records 
                     WHERE user_id = %s ORDER BY record_date ASC LIMIT 1) as first_weight
                FROM user_weight_records
                WHERE user_id = %s 
                  AND record_date >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
            """
            cursor.execute(sql, (user_id, user_id, user_id, days))
            result = cursor.fetchone()
            
            if result and result['record_count'] > 0:
                weight_change = float(result['latest_weight']) - float(result['first_weight']) if result['latest_weight'] and result['first_weight'] else 0
                return {
                    'recordCount': result['record_count'],
                    'minWeight': float(result['min_weight']),
                    'maxWeight': float(result['max_weight']),
                    'avgWeight': round(float(result['avg_weight']), 1),
                    'latestWeight': float(result['latest_weight']) if result['latest_weight'] else None,
                    'weightChange': round(weight_change, 1),
                    'trend': 'up' if weight_change > 0 else ('down' if weight_change < 0 else 'stable')
                }
            return None
