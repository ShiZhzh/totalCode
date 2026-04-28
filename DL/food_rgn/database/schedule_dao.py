"""
用户日程数据访问对象
"""
from datetime import datetime, timedelta
from database.db_connection import get_db_connection


def add_schedule(user_id, schedule_datetime, schedule_content):
    """添加或更新日程（同一时间点只能有一条日程）"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO user_schedules (user_id, schedule_datetime, schedule_content)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE 
                    schedule_content = %s, 
                    update_time = CURRENT_TIMESTAMP
            """
            cursor.execute(sql, (user_id, schedule_datetime, schedule_content, schedule_content))
            return cursor.lastrowid or cursor.rowcount


def get_schedules_by_date(user_id, date):
    """获取指定日期的所有日程"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT schedule_id, schedule_datetime, schedule_content, is_completed,
                       DATE_FORMAT(create_time, '%%Y-%%m-%%d %%H:%%i:%%s') as create_time,
                       DATE_FORMAT(update_time, '%%Y-%%m-%%d %%H:%%i:%%s') as update_time
                FROM user_schedules
                WHERE user_id = %s AND DATE(schedule_datetime) = %s
                ORDER BY schedule_datetime ASC
            """
            cursor.execute(sql, (user_id, date))
            return cursor.fetchall()


def get_schedules_range(user_id, start_date, end_date):
    """获取日期范围内的所有日程"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT schedule_id, schedule_datetime, schedule_content, is_completed,
                       DATE_FORMAT(create_time, '%%Y-%%m-%%d %%H:%%i:%%s') as create_time
                FROM user_schedules
                WHERE user_id = %s 
                  AND schedule_datetime BETWEEN %s AND %s
                ORDER BY schedule_datetime ASC
            """
            cursor.execute(sql, (user_id, f"{start_date} 00:00:00", f"{end_date} 23:59:59"))
            return cursor.fetchall()


def update_schedule_status(schedule_id, is_completed):
    """更新日程完成状态"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = "UPDATE user_schedules SET is_completed = %s WHERE schedule_id = %s"
            affected_rows = cursor.execute(sql, (is_completed, schedule_id))
            return affected_rows


def delete_schedule(schedule_id):
    """删除指定日程"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = "DELETE FROM user_schedules WHERE schedule_id = %s"
            affected_rows = cursor.execute(sql, (schedule_id,))
            return affected_rows


def get_upcoming_schedules(user_id, hours=24):
    """获取未来N小时内的待办日程"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT schedule_id, schedule_datetime, schedule_content, is_completed
                FROM user_schedules
                WHERE user_id = %s 
                  AND is_completed = 0
                  AND schedule_datetime BETWEEN NOW() AND DATE_ADD(NOW(), INTERVAL %s HOUR)
                ORDER BY schedule_datetime ASC
            """
            cursor.execute(sql, (user_id, hours))
            return cursor.fetchall()
