"""
用户体重记录管理路由
"""
from datetime import datetime
from flask import Blueprint, request, jsonify
from database.weight_dao import (
    add_weight_record, get_weight_record_by_date,
    get_weight_history, get_weight_range,
    delete_weight_record, get_latest_weight,
    get_weight_statistics
)

weight_bp = Blueprint('weight', __name__, url_prefix='/api/weight')


@weight_bp.route('/add', methods=['POST'])
def add_weight():
    """添加或更新体重记录"""
    try:
        user_id = request.form.get('userId', '').strip()
        record_date = request.form.get('recordDate', '').strip()
        weight = request.form.get('weight', '').strip()

        if not all([user_id, record_date, weight]):
            return jsonify({'success': False, 'error': '缺少必填参数'}), 400

        try:
            datetime.strptime(record_date, '%Y-%m-%d')
        except ValueError:
            return jsonify({'success': False, 'error': '日期格式错误，应为 yyyy-MM-dd'}), 400

        try:
            weight_value = float(weight)
            if weight_value <= 0 or weight_value > 999.9:
                return jsonify({'success': False, 'error': '体重值超出范围 (0-999.9 kg)'}), 400
        except ValueError:
            return jsonify({'success': False, 'error': '体重值格式错误'}), 400

        add_weight_record(user_id, record_date, weight_value)

        return jsonify({
            'success': True,
            'message': '体重记录已保存',
            'userId': user_id,
            'recordDate': record_date,
            'weight': weight_value
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@weight_bp.route('/getByDate', methods=['GET'])
def get_weight_by_date():
    """获取指定日期的体重记录"""
    try:
        user_id = request.args.get('userId', '').strip()
        record_date = request.args.get('recordDate', '').strip()

        if not user_id or not record_date:
            return jsonify({'success': False, 'error': '缺少参数'}), 400

        record = get_weight_record_by_date(user_id, record_date)

        if not record:
            return jsonify({'success': False, 'message': '该日期没有体重记录'}), 404

        return jsonify({
            'success': True,
            'record': {
                'recordDate': str(record['record_date']),
                'weight': float(record['weight']),
                'createTime': record['create_time'],
                'updateTime': record['update_time']
            }
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@weight_bp.route('/getHistory', methods=['GET'])
def get_history():
    """获取用户体重历史记录（近7天或指定天数）"""
    try:
        user_id = request.args.get('userId', '').strip()
        days = int(request.args.get('days', 7))

        if not user_id:
            return jsonify({'success': False, 'error': '缺少用户ID'}), 400

        if days < 1 or days > 365:
            return jsonify({'success': False, 'error': '天数范围应在 1-365 之间'}), 400

        records = get_weight_history(user_id, days)

        data = [{'date': str(r['record_date']), 'weight': float(r['weight'])} for r in records]

        return jsonify({
            'success': True,
            'userId': user_id,
            'days': days,
            'recordCount': len(data),
            'data': data
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@weight_bp.route('/getRange', methods=['GET'])
def get_range():
    """获取指定日期范围的体重记录"""
    try:
        user_id = request.args.get('userId', '').strip()
        start_date = request.args.get('startDate', '').strip()
        end_date = request.args.get('endDate', '').strip()

        if not all([user_id, start_date, end_date]):
            return jsonify({'success': False, 'error': '缺少参数'}), 400

        records = get_weight_range(user_id, start_date, end_date)

        data = [{'date': str(r['record_date']), 'weight': float(r['weight']), 'createTime': r['create_time']} for r in records]

        return jsonify({
            'success': True,
            'userId': user_id,
            'startDate': start_date,
            'endDate': end_date,
            'recordCount': len(data),
            'data': data
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@weight_bp.route('/delete', methods=['POST'])
def delete_weight():
    """删除指定日期的体重记录"""
    try:
        user_id = request.form.get('userId', '').strip()
        record_date = request.form.get('recordDate', '').strip()

        if not user_id or not record_date:
            return jsonify({'success': False, 'error': '缺少参数'}), 400

        affected_rows = delete_weight_record(user_id, record_date)

        if affected_rows == 0:
            return jsonify({'success': False, 'message': '记录不存在或已被删除'}), 404

        return jsonify({
            'success': True,
            'message': '体重记录已删除',
            'userId': user_id,
            'recordDate': record_date
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@weight_bp.route('/getLatest', methods=['GET'])
def get_latest():
    """获取用户最新的体重记录"""
    try:
        user_id = request.args.get('userId', '').strip()

        if not user_id:
            return jsonify({'success': False, 'error': '缺少用户ID'}), 400

        record = get_latest_weight(user_id)

        if not record:
            return jsonify({'success': False, 'message': '暂无体重记录'}), 404

        return jsonify({
            'success': True,
            'userId': user_id,
            'latestRecord': {
                'date': str(record['record_date']),
                'weight': float(record['weight'])
            }
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@weight_bp.route('/getStatistics', methods=['GET'])
def get_statistics():
    """获取体重统计数据（用于图表展示）"""
    try:
        user_id = request.args.get('userId', '').strip()
        days = int(request.args.get('days', 30))

        if not user_id:
            return jsonify({'success': False, 'error': '缺少用户ID'}), 400

        if days < 1 or days > 365:
            return jsonify({'success': False, 'error': '天数范围应在 1-365 之间'}), 400

        stats = get_weight_statistics(user_id, days)

        if not stats:
            return jsonify({'success': False, 'message': '暂无统计数据'}), 404

        return jsonify({
            'success': True,
            'userId': user_id,
            'period': f'近{days}天',
            'statistics': stats
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
