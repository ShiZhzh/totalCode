"""
用户画像数据访问对象
"""
from datetime import datetime
from database.db_connection import get_db_connection


def auto_generate_user_id():
    """自动生成用户ID（格式：U001、U002...）"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT user_id FROM user_base_info ORDER BY user_id DESC LIMIT 1")
            result = cursor.fetchone()
            if result and result['user_id'].startswith('U'):
                last_num = int(result['user_id'][1:])
                return f"U{last_num + 1:03d}"
            return "U001"


def save_user_profile_to_db(user_id, gender, age, height, weight, bmi, 
                            disease_labels, body_status, body_weight, taste_preferences):
    """保存用户画像到数据库（4张表）"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            now = datetime.now()
            
            # 1. 插入基础信息表（datetime类型，不需要格式化）
            sql_base = """
                INSERT INTO user_base_info (user_id, gender, age, height, weight, bmi, create_time, update_time)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(sql_base, (user_id, gender, int(age), float(height), float(weight), float(bmi), now, now))
            
            # 2. 插入疾病标签表
            if disease_labels:
                sql_disease = """
                    INSERT INTO user_disease_tag (user_id, tag_name, weight)
                    VALUES (%s, %s, %s)
                """
                for disease in disease_labels:
                    cursor.execute(sql_disease, (user_id, disease['标签名'], disease['权重']))
            
            # 3. 插入身体状态标签表
            sql_physical = """
                INSERT INTO user_physical_state (user_id, tag_name, weight)
                VALUES (%s, %s, %s)
            """
            cursor.execute(sql_physical, (user_id, body_status, body_weight))
            
            # 4. 插入饮食偏好标签表
            if taste_preferences:
                sql_diet = """
                    INSERT INTO user_diet_preference (user_id, tag_name, weight)
                    VALUES (%s, %s, %s)
                """
                for taste in taste_preferences:
                    cursor.execute(sql_diet, (user_id, taste['标签名'], float(taste['权重'])))


def get_user_profile_from_db(user_id):
    """从数据库获取用户画像（查询4张表并组装）"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            # 1. 查询基础信息
            cursor.execute("SELECT * FROM user_base_info WHERE user_id = %s", (user_id,))
            base_info = cursor.fetchone()
            if not base_info:
                return None
            
            # 2. 查询疾病标签
            cursor.execute("SELECT tag_name, weight FROM user_disease_tag WHERE user_id = %s", (user_id,))
            disease_tags = [{"标签名": row['tag_name'], "权重": float(row['weight'])} for row in cursor.fetchall()]
            
            # 3. 查询身体状态标签
            cursor.execute("SELECT tag_name, weight FROM user_physical_state WHERE user_id = %s", (user_id,))
            physical_state = cursor.fetchone()
            body_tag = {"标签名": physical_state['tag_name'], "权重": float(physical_state['weight'])} if physical_state else {}
            
            # 4. 查询饮食偏好标签
            cursor.execute("SELECT tag_name, weight FROM user_diet_preference WHERE user_id = %s", (user_id,))
            diet_tags = [{"标签名": row['tag_name'], "权重": float(row['weight'])} for row in cursor.fetchall()]
            
            # 5. 组装用户画像
            profile = {
                "基础信息": {
                    "用户ID": base_info['user_id'],
                    "性别": base_info['gender'],
                    "年龄": int(base_info['age']),
                    "身高(m)": float(base_info['height']),
                    "体重(kg)": float(base_info['weight']),
                    "BMI": float(base_info['bmi']),
                    "创建时间": base_info['create_time'].strftime("%Y-%m-%d %H:%M:%S") if isinstance(base_info['create_time'], datetime) else str(base_info['create_time']),
                    "更新时间": base_info['update_time'].strftime("%Y-%m-%d %H:%M:%S") if isinstance(base_info['update_time'], datetime) else str(base_info['update_time'])
                },
                "核心标签": {
                    "疾病标签": disease_tags,
                    "身体状态标签": body_tag,
                    "饮食偏好标签": diet_tags
                }
            }
            return profile


def update_user_profile_in_db(user_id, gender, age, height, weight, bmi,
                               disease_labels, body_status, body_weight, taste_preferences):
    """更新用户画像到数据库（删除旧标签，插入新标签）"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            now = datetime.now()
            
            # 1. 更新基础信息表（datetime类型）
            sql_update_base = """
                UPDATE user_base_info 
                SET gender=%s, age=%s, height=%s, weight=%s, bmi=%s, update_time=%s
                WHERE user_id=%s
            """
            cursor.execute(sql_update_base, (gender, int(age), float(height), float(weight), float(bmi), now, user_id))
            
            # 2. 删除旧的疾病标签，插入新的
            cursor.execute("DELETE FROM user_disease_tag WHERE user_id = %s", (user_id,))
            if disease_labels:
                sql_disease = "INSERT INTO user_disease_tag (user_id, tag_name, weight) VALUES (%s, %s, %s)"
                for disease in disease_labels:
                    cursor.execute(sql_disease, (user_id, disease['标签名'], disease['权重']))
            
            # 3. 更新身体状态标签（user_id有唯一约束，直接UPDATE）
            cursor.execute("UPDATE user_physical_state SET tag_name=%s, weight=%s WHERE user_id=%s",
                          (body_status, float(body_weight), user_id))
            
            # 4. 删除旧的饮食偏好标签，插入新的
            cursor.execute("DELETE FROM user_diet_preference WHERE user_id = %s", (user_id,))
            if taste_preferences:
                sql_diet = "INSERT INTO user_diet_preference (user_id, tag_name, weight) VALUES (%s, %s, %s)"
                for taste in taste_preferences:
                    cursor.execute(sql_diet, (user_id, taste['标签名'], float(taste['权重'])))


def check_user_exists(user_id):
    """检查用户ID是否存在"""
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT user_id FROM user_base_info WHERE user_id = %s", (user_id,))
            return cursor.fetchone() is not None
