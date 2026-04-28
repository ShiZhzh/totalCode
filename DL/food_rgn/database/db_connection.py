"""
数据库连接管理
"""
import pymysql
from pymysql import cursors
from contextlib import contextmanager
from config import DB_CONFIG


@contextmanager
def get_db_connection():
    """获取数据库连接的上下文管理器"""
    connection = pymysql.connect(**DB_CONFIG, cursorclass=cursors.DictCursor)
    try:
        yield connection
        connection.commit()
    except Exception as e:
        connection.rollback()
        raise e
    finally:
        connection.close()
