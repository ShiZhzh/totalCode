"""
用户认证和画像路由
"""
from flask import Blueprint, request, jsonify
from utils.common import hash_password, generate_token, verify_token, calculate_bmi
from database.user_profile_dao import (
    auto_generate_user_id, save_user_profile_to_db, 
    get_user_profile_from_db, update_user_profile_in_db
)
from database.user_dao import (
    save_user_credentials, get_user_by_username,
    check_username_exists, get_username_by_user_id
)
from services.recommendation_service import get_dish_recommendations

user_bp = Blueprint('user', __name__, url_prefix='/api/user')


@user_bp.route('/register', methods=['POST'])
def register_user():
    """用户注册接口"""
    try:
        # 获取参数
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        gender = request.form.get('gender', '').strip()
        age = request.form.get('age', '').strip()
        height = request.form.get('height', '').strip()
        weight = request.form.get('weight', '').strip()
        has_hypertension = request.form.get('hasHypertension', 'false').lower() == 'true'
        has_diabetes = request.form.get('hasDiabetes', 'false').lower() == 'true'
        taste_preferences = request.form.get('tastePreferences', '').strip()
        
        # 参数校验
        if not all([username, password, gender, age, height, weight]):
            return jsonify({'success': False, 'error': '缺少必填参数'}), 400
        
        # 检查用户名是否已存在（从数据库查询）
        if check_username_exists(username):
            return jsonify({'success': False, 'error': '用户名已存在'}), 400
        
        # 转换数据类型（确保类型正确）
        age = int(age)
        height = float(height)
        weight = float(weight)
        taste_list = [t.strip() for t in taste_preferences.split(',') if t.strip()]
        
        # 计算BMI
        bmi, body_status = calculate_bmi(height, weight)
        
        # 生成用户ID
        user_id = auto_generate_user_id()
        
        # 生成用户画像数据（确保权重为float）
        disease_labels = []
        if has_hypertension:
            disease_labels.append({"标签名": "高血压", "权重": 100.0})
        if has_diabetes:
            disease_labels.append({"标签名": "糖尿病", "权重": 100.0})
        
        body_weight = 90.0 if body_status in ["超重", "肥胖"] else 0.0
        taste_tags = [{"标签名": pref, "权重": 70.0} for pref in taste_list]
        
        # 保存到数据库
        save_user_profile_to_db(user_id, gender, age, height, weight, bmi,
                                disease_labels, body_status, body_weight, taste_tags)
        
        # 保存用户凭证到数据库
        hashed_pwd = hash_password(password)
        save_user_credentials(user_id, username, hashed_pwd)
        
        # 生成token
        token = generate_token(user_id)
        
        # 获取完整画像
        profile = get_user_profile_from_db(user_id)
        
        return jsonify({
            'success': True,
            'message': '注册成功',
            'userId': user_id,
            'username': username,
            'token': token,
            'profile': profile
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@user_bp.route('/login', methods=['POST'])
def login_user():
    """用户登录接口"""
    try:
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        if not username or not password:
            return jsonify({'success': False, 'error': '用户名和密码不能为空'}), 400
        
        # 从数据库验证用户名和密码
        user = get_user_by_username(username)
        
        if not user:
            return jsonify({'success': False, 'error': '用户名或密码错误'}), 401
        
        if user['user_pwd'] != hash_password(password):
            return jsonify({'success': False, 'error': '用户名或密码错误'}), 401
        
        user_id = user['user_id']
        
        # 生成token
        token = generate_token(user_id)
        
        # 获取用户画像
        profile = get_user_profile_from_db(user_id)
        
        return jsonify({
            'success': True,
            'message': '登录成功',
            'userId': user_id,
            'username': username,
            'token': token,
            'profile': profile
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@user_bp.route('/profile', methods=['GET'])
def get_user_profile():
    """获取用户画像"""
    try:
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        user_id = verify_token(token)
        
        if not user_id:
            return jsonify({'success': False, 'error': '无效的token或token已过期'}), 401
        
        # 从数据库获取画像
        profile = get_user_profile_from_db(user_id)
        
        if not profile:
            return jsonify({'success': False, 'error': '用户不存在'}), 404
        
        # 从数据库查找用户名
        username = get_username_by_user_id(user_id)
        
        return jsonify({
            'success': True,
            'userId': user_id,
            'username': username or user_id,
            'profile': profile
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@user_bp.route('/profile/update', methods=['POST'])
def update_user_profile():
    """更新用户画像"""
    try:
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        user_id = verify_token(token)
        
        if not user_id:
            return jsonify({'success': False, 'error': '无效的token或token已过期'}), 401
        
        # 获取当前画像
        current_profile = get_user_profile_from_db(user_id)
        if not current_profile:
            return jsonify({'success': False, 'error': '用户不存在'}), 404
        
        # 获取更新参数（确保类型转换）
        gender = request.form.get('gender') or current_profile['基础信息']['性别']
        age = int(request.form.get('age', current_profile['基础信息']['年龄']))
        height = float(request.form.get('height', current_profile['基础信息']['身高(m)']))
        weight = float(request.form.get('weight', current_profile['基础信息']['体重(kg)']))
        
        has_hypertension = request.form.get('hasHypertension')
        has_diabetes = request.form.get('hasDiabetes')
        taste_preferences = request.form.get('tastePreferences')
        
        # 处理疾病标签
        if has_hypertension is not None or has_diabetes is not None:
            disease_labels = []
            hypertension = (has_hypertension.lower() == 'true') if has_hypertension else any(d['标签名'] == '高血压' for d in current_profile['核心标签']['疾病标签'])
            diabetes = (has_diabetes.lower() == 'true') if has_diabetes else any(d['标签名'] == '糖尿病' for d in current_profile['核心标签']['疾病标签'])
            
            if hypertension:
                disease_labels.append({"标签名": "高血压", "权重": 100.0})
            if diabetes:
                disease_labels.append({"标签名": "糖尿病", "权重": 100.0})
        else:
            disease_labels = current_profile['核心标签']['疾病标签']
        
        # 重新计算BMI和身体状态
        bmi, body_status = calculate_bmi(height, weight)
        body_weight = 90.0 if body_status in ["超重", "肥胖"] else 0.0
        
        # 处理饮食偏好
        if taste_preferences:
            taste_list = [t.strip() for t in taste_preferences.split(',') if t.strip()]
            taste_tags = [{"标签名": pref, "权重": 70.0} for pref in taste_list]
        else:
            taste_tags = current_profile['核心标签']['饮食偏好标签']
        
        # 更新数据库
        update_user_profile_in_db(user_id, gender, age, height, weight, bmi,
                                 disease_labels, body_status, body_weight, taste_tags)
        
        # 获取更新后的画像
        updated_profile = get_user_profile_from_db(user_id)
        
        return jsonify({
            'success': True,
            'message': '用户画像更新成功',
            'profile': updated_profile
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@user_bp.route('/recommend', methods=['GET'])
def recommend_dishes():
    """基于用户画像推荐菜品"""
    try:
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        user_id = verify_token(token)
        
        if not user_id:
            return jsonify({'success': False, 'error': '无效的token或token已过期'}), 401
        
        top_n = int(request.args.get('topN', 5))
        
        # 获取用户画像
        profile = get_user_profile_from_db(user_id)
        if not profile:
            return jsonify({'success': False, 'error': '用户画像不存在'}), 404
        
        # 获取推荐菜品
        dish_scores = get_dish_recommendations(profile, top_n)
        
        return jsonify({
            'success': True,
            'userId': user_id,
            'recommendDishes': dish_scores,
            'totalMatched': len(dish_scores)
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
