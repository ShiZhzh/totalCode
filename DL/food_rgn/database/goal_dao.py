"""
用户目标数据访问对象
"""
from database.db_connection import get_db_connection


def set_user_goal(user_id, target_weight, nutrition_plan, plan_desc=''):
    """设置或更新用户目标（每个用户只能有一个目标）"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO user_goals (user_id, target_weight, nutrition_plan, plan_desc)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE 
                    target_weight = %s,
                    nutrition_plan = %s,
                    plan_desc = %s,
                    update_time = CURRENT_TIMESTAMP
            """
            cursor.execute(sql, (user_id, target_weight, nutrition_plan, plan_desc,
                                target_weight, nutrition_plan, plan_desc))
            return cursor.lastrowid or cursor.rowcount


def get_user_goal(user_id):
    """获取用户目标"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = """
                SELECT goal_id, user_id, target_weight, nutrition_plan, plan_desc,
                       DATE_FORMAT(create_time, '%%Y-%%m-%%d %%H:%%i:%%s') as create_time,
                       DATE_FORMAT(update_time, '%%Y-%%m-%%d %%H:%%i:%%s') as update_time
                FROM user_goals
                WHERE user_id = %s
            """
            cursor.execute(sql, (user_id,))
            return cursor.fetchone()


def delete_user_goal(user_id):
    """删除用户目标"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            sql = "DELETE FROM user_goals WHERE user_id = %s"
            affected_rows = cursor.execute(sql, (user_id,))
            return affected_rows


def get_goal_progress(user_id):
    """获取目标完成进度（基于体重记录）"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            # 获取目标体重
            cursor.execute("SELECT target_weight FROM user_goals WHERE user_id = %s", (user_id,))
            goal = cursor.fetchone()
            if not goal:
                return None
            
            target_weight = float(goal['target_weight'])
            
            # 获取初始体重（用户画像）
            cursor.execute("SELECT weight as initial_weight FROM user_base_info WHERE user_id = %s", (user_id,))
            base_info = cursor.fetchone()
            if not base_info:
                return None
            
            initial_weight = float(base_info['initial_weight'])
            
            # 获取最新体重记录
            cursor.execute("""
                SELECT weight as current_weight 
                FROM user_weight_records 
                WHERE user_id = %s 
                ORDER BY record_date DESC 
                LIMIT 1
            """, (user_id,))
            latest = cursor.fetchone()
            
            current_weight = float(latest['current_weight']) if latest else initial_weight
            
            # 计算进度
            total_change_needed = target_weight - initial_weight
            current_change = current_weight - initial_weight
            
            if total_change_needed == 0:
                progress_percent = 100.0
            else:
                progress_percent = round((current_change / total_change_needed) * 100, 1)
            
            remaining = round(current_weight - target_weight, 1)
            
            return {
                'targetWeight': target_weight,
                'initialWeight': initial_weight,
                'currentWeight': current_weight,
                'progressPercent': progress_percent,
                'remaining': remaining,
                'status': 'completed' if abs(remaining) < 0.5 else ('on_track' if remaining * total_change_needed > 0 else 'need_adjust')
            }
