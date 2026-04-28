"""
用户凭证数据访问对象
"""
from datetime import datetime
from database.db_connection import get_db_connection


def save_user_credentials(user_id, username, hashed_password):
    """保存用户凭证到数据库"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO users (user_id, username, user_pwd)
                VALUES (%s, %s, %s)
            """
            cursor.execute(sql, (user_id, username, hashed_password))


def get_user_by_username(username):
    """根据用户名查询用户"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = "SELECT user_id, username, user_pwd FROM users WHERE username = %s"
            cursor.execute(sql, (username,))
            return cursor.fetchone()


def check_username_exists(username):
    """检查用户名是否已存在"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) as count FROM users WHERE username = %s", (username,))
            result = cursor.fetchone()
            return result['count'] > 0


def get_username_by_user_id(user_id):
    """根据user_id查询用户名"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT username FROM users WHERE user_id = %s", (user_id,))
            result = cursor.fetchone()
            return result['username'] if result else None
