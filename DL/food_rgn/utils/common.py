"""
通用工具函数
"""
import hashlib
import jwt
from datetime import datetime, timedelta
from config import JWT_SECRET_KEY, JWT_ALGORITHM, JWT_EXPIRATION_HOURS


def hash_password(password):
    """使用SHA256加密密码"""
    return hashlib.sha256(password.encode('utf-8')).hexdigest()


def generate_token(user_id):
    """生成JWT令牌"""
    payload = {
        'user_id': user_id,
        'exp': datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS),
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def verify_token(token):
    """验证JWT令牌"""
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload['user_id']
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def calculate_bmi(height, weight):
    """计算BMI并返回状态标签"""
    bmi = round(weight / (height ** 2), 1)
    if bmi < 18.5:
        status = "偏瘦"
    elif 18.5 <= bmi <= 23.9:
        status = "正常"
    elif 24.0 <= bmi <= 27.9:
        status = "超重"
    else:
        status = "肥胖"
    return bmi, status
