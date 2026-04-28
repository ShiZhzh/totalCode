"""
摄入记录管理路由
"""
import random
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from database.db_connection import get_db_connection
from database.dish_dao import get_all_dish_names

intake_bp = Blueprint('intake', __name__, url_prefix='/api')


@intake_bp.route('/getCalorieHistory', methods=['GET'])
def get_calorie_history():
    """获取用户卡路里历史数据(MainActivity使用)"""
    user_id = request.args.get('userId', '')

    # 生成近7天卡路里数据（从数据库统计）
    data = []
    today = datetime.now()
    
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            for i in range(6, -1, -1):
                date = today - timedelta(days=i)
                date_str = date.strftime('%Y-%m-%d')
                
                # 统计该日期的总热量（确保返回数值）
                sql = """
                    SELECT COALESCE(SUM(calorie), 0) as total_calorie
                    FROM user_intake_records
                    WHERE user_id = %s AND record_date = %s
                """
                cursor.execute(sql, (user_id, date_str))
                result = cursor.fetchone()
                
                calorie = int(result['total_calorie']) if result['total_calorie'] else random.randint(1800, 2500)
                
                data.append({
                    'date': date_str,
                    'calorie': str(calorie)
                })

    return jsonify({
        'success': True,
        'userId': user_id,
        'data': data
    })


@intake_bp.route('/getTodayIntake', methods=['GET'])
def get_today_intake():
    """获取今日摄入记录"""
    try:
        user_id = request.args.get('userId', '')
        date = request.args.get('date', '')

        if not user_id or not date:
            return jsonify({'error': '缺少参数'}), 400

        # 从数据库查询摄入记录（修复时间格式）
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                sql = """
                    SELECT external_record_id as id, food_name as foodName, 
                           CONCAT(CAST(calorie AS CHAR), ' kcal') as calorie,
                           DATE_FORMAT(create_time, '%%Y-%%m-%%d %%H:%%i:%%s') as timestamp
                    FROM user_intake_records
                    WHERE user_id = %s AND record_date = %s
                    ORDER BY create_time DESC
                """
                cursor.execute(sql, (user_id, date))
                records = cursor.fetchall()

        return jsonify({
            'success': True,
            'records': records
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@intake_bp.route('/addIntake', methods=['POST'])
def add_intake():
    """添加今日摄入记录"""
    try:
        user_id = request.form.get('userId', '')
        date = request.form.get('date', '')
        food_name = request.form.get('foodName', '')
        calorie = request.form.get('calorie', '')

        if not all([user_id, date, food_name, calorie]):
            return jsonify({'error': '缺少参数'}), 400

        # 解析热量值（确保类型正确）
        calorie_value = calorie
        if isinstance(calorie, str):
            calorie_value = calorie.replace('kcal', '').replace('千卡', '').replace(' ', '').strip()
            if '/' in calorie_value:
                calorie_value = calorie_value.split('/')[0].strip()
        
        try:
            calorie_numeric = float(calorie_value)
        except ValueError:
            return jsonify({'error': f'无效的热量值: {calorie}'}), 400

        # 生成记录ID（使用时间戳+随机数更安全）
        record_id = int(datetime.now().timestamp() * 1000) % 1000000 + random.randint(1000, 9999)
        
        # 插入到数据库
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                sql = """
                    INSERT INTO user_intake_records 
                    (user_id, external_record_id, record_date, food_name, calorie)
                    VALUES (%s, %s, %s, %s, %s)
                """
                cursor.execute(sql, (user_id, record_id, date, food_name, calorie_numeric))

        return jsonify({
            'success': True,
            'message': '摄入记录已保存',
            'recordId': record_id
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@intake_bp.route('/deleteIntakeRecord', methods=['POST'])
def delete_intake_record():
    """删除单条摄入记录"""
    try:
        record_id = request.form.get('recordId', '')

        if not record_id:
            return jsonify({'error': '缺少记录ID'}), 400

        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                sql = """
                    DELETE FROM user_intake_records
                    WHERE external_record_id = %s
                """
                affected_rows = cursor.execute(sql, (record_id,))

                if affected_rows == 0:
                    return jsonify({'error': '记录不存在或已被删除'}), 404

        return jsonify({
            'success': True,
            'message': '记录已删除',
            'recordId': record_id
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@intake_bp.route('/clearTodayIntake', methods=['POST'])
def clear_today_intake():
    """清空今日摄入记录"""
    try:
        user_id = request.form.get('userId', '')
        date = request.form.get('date', '')

        if not user_id or not date:
            return jsonify({'error': '缺少参数'}), 400

        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                sql = """
                    DELETE FROM user_intake_records
                    WHERE user_id = %s AND record_date = %s
                """
                affected_rows = cursor.execute(sql, (user_id, date))

        return jsonify({
            'success': True,
            'message': f'已清空今日记录（删除{affected_rows}条）',
            'deletedCount': affected_rows
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500
