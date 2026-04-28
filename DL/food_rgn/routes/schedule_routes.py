"""
用户日程管理路由
"""
from datetime import datetime
from flask import Blueprint, request, jsonify
from database.schedule_dao import (
    add_schedule, get_schedules_by_date, get_schedules_range,
    update_schedule_status, delete_schedule, get_upcoming_schedules
)

schedule_bp = Blueprint('schedule', __name__, url_prefix='/api/schedule')


@schedule_bp.route('/add', methods=['POST'])
def add_schedule_route():
    """添加或更新日程"""
    try:
        user_id = request.form.get('userId', '').strip()
        schedule_datetime = request.form.get('scheduleDatetime', '').strip()
        schedule_content = request.form.get('scheduleContent', '').strip()

        if not all([user_id, schedule_datetime, schedule_content]):
            return jsonify({'success': False, 'error': '缺少必填参数'}), 400

        # 验证日期时间格式
        try:
            datetime.strptime(schedule_datetime, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            return jsonify({'success': False, 'error': '日期时间格式错误，应为 yyyy-MM-dd HH:mm:ss'}), 400

        add_schedule(user_id, schedule_datetime, schedule_content)

        return jsonify({
            'success': True,
            'message': '日程已保存',
            'userId': user_id,
            'scheduleDatetime': schedule_datetime,
            'scheduleContent': schedule_content
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@schedule_bp.route('/getByDate', methods=['GET'])
def get_schedules_by_date_route():
    """获取指定日期的所有日程"""
    try:
        user_id = request.args.get('userId', '').strip()
        date = request.args.get('date', '').strip()

        if not user_id or not date:
            return jsonify({'success': False, 'error': '缺少参数'}), 400

        schedules = get_schedules_by_date(user_id, date)

        data = []
        for schedule in schedules:
            data.append({
                'scheduleId': schedule['schedule_id'],
                'scheduleDatetime': str(schedule['schedule_datetime']),
                'scheduleContent': schedule['schedule_content'],
                'isCompleted': bool(schedule['is_completed']),
                'createTime': schedule['create_time'],
                'updateTime': schedule['update_time']
            })

        return jsonify({
            'success': True,
            'userId': user_id,
            'date': date,
            'count': len(data),
            'schedules': data
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@schedule_bp.route('/getRange', methods=['GET'])
def get_schedules_range_route():
    """获取日期范围内的所有日程"""
    try:
        user_id = request.args.get('userId', '').strip()
        start_date = request.args.get('startDate', '').strip()
        end_date = request.args.get('endDate', '').strip()

        if not all([user_id, start_date, end_date]):
            return jsonify({'success': False, 'error': '缺少参数'}), 400

        schedules = get_schedules_range(user_id, start_date, end_date)

        data = []
        for schedule in schedules:
            data.append({
                'scheduleId': schedule['schedule_id'],
                'scheduleDatetime': str(schedule['schedule_datetime']),
                'scheduleContent': schedule['schedule_content'],
                'isCompleted': bool(schedule['is_completed']),
                'createTime': schedule['create_time']
            })

        return jsonify({
            'success': True,
            'userId': user_id,
            'startDate': start_date,
            'endDate': end_date,
            'count': len(data),
            'schedules': data
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@schedule_bp.route('/updateStatus', methods=['POST'])
def update_status():
    """更新日程完成状态"""
    try:
        schedule_id = request.form.get('scheduleId', '').strip()
        is_completed = request.form.get('isCompleted', '').strip().lower() == 'true'

        if not schedule_id:
            return jsonify({'success': False, 'error': '缺少日程ID'}), 400

        affected_rows = update_schedule_status(schedule_id, 1 if is_completed else 0)

        if affected_rows == 0:
            return jsonify({'success': False, 'message': '日程不存在'}), 404

        return jsonify({
            'success': True,
            'message': '日程状态已更新',
            'scheduleId': schedule_id,
            'isCompleted': is_completed
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@schedule_bp.route('/delete', methods=['POST'])
def delete_schedule_route():
    """删除日程"""
    try:
        schedule_id = request.form.get('scheduleId', '').strip()

        if not schedule_id:
            return jsonify({'success': False, 'error': '缺少日程ID'}), 400

        affected_rows = delete_schedule(schedule_id)

        if affected_rows == 0:
            return jsonify({'success': False, 'message': '日程不存在或已被删除'}), 404

        return jsonify({
            'success': True,
            'message': '日程已删除',
            'scheduleId': schedule_id
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@schedule_bp.route('/getUpcoming', methods=['GET'])
def get_upcoming():
    """获取未来N小时内的待办日程"""
    try:
        user_id = request.args.get('userId', '').strip()
        hours = int(request.args.get('hours', 24))

        if not user_id:
            return jsonify({'success': False, 'error': '缺少用户ID'}), 400

        schedules = get_upcoming_schedules(user_id, hours)

        data = []
        for schedule in schedules:
            data.append({
                'scheduleId': schedule['schedule_id'],
                'scheduleDatetime': str(schedule['schedule_datetime']),
                'scheduleContent': schedule['schedule_content'],
                'isCompleted': bool(schedule['is_completed'])
            })

        return jsonify({
            'success': True,
            'userId': user_id,
            'hours': hours,
            'count': len(data),
            'upcomingSchedules': data
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
