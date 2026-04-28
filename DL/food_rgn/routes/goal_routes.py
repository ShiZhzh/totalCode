"""
用户目标管理路由
"""
from flask import Blueprint, request, jsonify
from database.goal_dao import (
    set_user_goal, get_user_goal, delete_user_goal, get_goal_progress
)

goal_bp = Blueprint('goal', __name__, url_prefix='/api/goal')


@goal_bp.route('/set', methods=['POST'])
def set_goal():
    """设置或更新用户目标"""
    try:
        user_id = request.form.get('userId', '').strip()
        target_weight = request.form.get('targetWeight', '').strip()
        nutrition_plan = request.form.get('nutritionPlan', '').strip()
        plan_desc = request.form.get('planDesc', '').strip()

        if not all([user_id, target_weight, nutrition_plan]):
            return jsonify({'success': False, 'error': '缺少必填参数'}), 400

        # 验证目标体重
        try:
            weight_value = float(target_weight)
            if weight_value <= 0 or weight_value > 999.9:
                return jsonify({'success': False, 'error': '目标体重超出范围 (0-999.9 kg)'}), 400
        except ValueError:
            return jsonify({'success': False, 'error': '目标体重格式错误'}), 400

        set_user_goal(user_id, weight_value, nutrition_plan, plan_desc)

        return jsonify({
            'success': True,
            'message': '目标已设置',
            'userId': user_id,
            'targetWeight': weight_value,
            'nutritionPlan': nutrition_plan,
            'planDesc': plan_desc
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@goal_bp.route('/get', methods=['GET'])
def get_goal():
    """获取用户目标"""
    try:
        user_id = request.args.get('userId', '').strip()

        if not user_id:
            return jsonify({'success': False, 'error': '缺少用户ID'}), 400

        goal = get_user_goal(user_id)

        if not goal:
            return jsonify({'success': False, 'message': '尚未设置目标'}), 404

        return jsonify({
            'success': True,
            'goal': {
                'goalId': goal['goal_id'],
                'userId': goal['user_id'],
                'targetWeight': float(goal['target_weight']),
                'nutritionPlan': goal['nutrition_plan'],
                'planDesc': goal['plan_desc'],
                'createTime': goal['create_time'],
                'updateTime': goal['update_time']
            }
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@goal_bp.route('/delete', methods=['POST'])
def delete_goal():
    """删除用户目标"""
    try:
        user_id = request.form.get('userId', '').strip()

        if not user_id:
            return jsonify({'success': False, 'error': '缺少用户ID'}), 400

        affected_rows = delete_user_goal(user_id)

        if affected_rows == 0:
            return jsonify({'success': False, 'message': '目标不存在或已被删除'}), 404

        return jsonify({
            'success': True,
            'message': '目标已删除',
            'userId': user_id
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@goal_bp.route('/getProgress', methods=['GET'])
def get_progress():
    """获取目标完成进度"""
    try:
        user_id = request.args.get('userId', '').strip()

        if not user_id:
            return jsonify({'success': False, 'error': '缺少用户ID'}), 400

        progress = get_goal_progress(user_id)

        if not progress:
            return jsonify({'success': False, 'message': '未找到目标或体重数据'}), 404

        return jsonify({
            'success': True,
            'userId': user_id,
            'progress': progress
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
