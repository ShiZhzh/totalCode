import base64
import os
import time
from http.cookies import SimpleCookie
from functools import wraps

from config import config

# 简单的内存会话存储
SESSIONS = {}
SESSION_DURATION = 3600 * 24  # 24小时

class AuthManager:
    def __init__(self):
        self.users = {user['username']: user for user in config.get_users()}

    def verify_password(self, username, password):
        """验证用户名和密码"""
        user = self.users.get(username)
        if user and user['password'] == password:
            return user
        return None

    def create_session(self, username):
        """为用户创建新会话"""
        session_id = base64.b64encode(os.urandom(24)).decode('utf-8')
        expires = time.time() + SESSION_DURATION
        SESSIONS[session_id] = {'username': username, 'expires': expires}
        return session_id, expires

    def get_session(self, handler):
        """从请求中获取会话"""
        cookie_header = handler.headers.get('Cookie')
        if not cookie_header:
            return None
        
        cookie = SimpleCookie()
        cookie.load(cookie_header)
        if 'session_id' not in cookie:
            return None

        session_id = cookie['session_id'].value
        session = SESSIONS.get(session_id)

        if session and time.time() < session['expires']:
            return session
        
        # 清理过期的会话
        if session_id in SESSIONS:
            del SESSIONS[session_id]
        return None

    def delete_session(self, handler):
        """删除会话"""
        cookie_header = handler.headers.get('Cookie')
        if not cookie_header:
            return

        cookie = SimpleCookie()
        cookie.load(cookie_header)
        if 'session_id' in cookie:
            session_id = cookie['session_id'].value
            if session_id in SESSIONS:
                del SESSIONS[session_id]

auth_manager = AuthManager()

def require_auth(method):
    """一个装饰器，用于保护需要认证的处理器方法"""
    @wraps(method)
    def wrapper(handler, *args, **kwargs):
        if handler.path in ['/login', '/api/login']:
            return method(handler, *args, **kwargs)

        session = auth_manager.get_session(handler)
        if session:
            return method(handler, *args, **kwargs)
        else:
            # 如果是API请求，返回401 Unauthorized
            if handler.path.startswith('/api/'):
                handler.send_response(401)
                handler.send_header('Content-Type', 'application/json; charset=utf-8')
                handler.end_headers()
                handler.wfile.write(b'{"error": "Unauthorized"}')
                return None
            else:
                # 其他请求重定向到登录页面
                handler.send_response(302)
                handler.send_header('Location', '/login')
                handler.end_headers()
                return None

    return wrapper
