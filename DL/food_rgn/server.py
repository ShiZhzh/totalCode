"""
Flask应用主文件
"""
from datetime import datetime
from flask import Flask, jsonify, request
from werkzeug.exceptions import RequestEntityTooLarge
from config import HOST, PORT
from database.db_connection import get_db_connection
from routes.user_routes import user_bp
from routes.dish_routes import dish_bp
from routes.intake_routes import intake_bp
from routes.weight_routes import weight_bp
from routes.schedule_routes import schedule_bp
from routes.goal_routes import goal_bp
from routes.ai_routes import ai_bp
from routes.agent_routes import agent_bp
# 必须放在最最顶部！！！
import os
import sys

# 解决 OpenMP 冲突
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["OMP_NUM_THREADS"] = "1"

# 解决 ultralytics gbk 编码错误
os.environ["PYTHONIOENCODING"] = "utf-8"

# 强制指定 numpy 库路径（解决找不到 dll 问题）
os.environ["PATH"] = r"D:\A_IDE\Anaconda\envs\dlv130\Lib\site-packages\numpy.libs" + os.pathsep + os.environ["PATH"]
app = Flask(__name__)

# 配置最大请求体大小为 10MB（Base64编码后的图片会比原始图片大约33%）
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB

# 注册蓝图
app.register_blueprint(user_bp)
app.register_blueprint(dish_bp)
app.register_blueprint(intake_bp)
app.register_blueprint(weight_bp)
app.register_blueprint(schedule_bp)
app.register_blueprint(goal_bp)
app.register_blueprint(ai_bp)
app.register_blueprint(agent_bp)


@app.route('/')
def index():
    """服务器状态检查"""
    return jsonify({
        'success': True,
        'status': 'running',
        'service': 'Food Project Backend',
        'version': '3.0',
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    })


@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'success': False,
        'error': '接口不存在',
        'message': '请检查API路径是否正确'
    }), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'success': False,
        'error': '服务器内部错误'
    }), 500


@app.errorhandler(413)
@app.errorhandler(RequestEntityTooLarge)
def request_entity_too_large(error):
    """请求体过大错误处理"""
    print(f"⚠️  请求体过大: {error}")
    return jsonify({
        'success': False,
        'error': '图片文件过大，请上传小于5MB的图片'
    }), 413


@app.before_request
def before_request():
    """请求前检查，记录大请求"""
    if request.content_length:
        size_mb = request.content_length / (1024 * 1024)
        if size_mb > 8:
            print(f"⚠️  收到大请求: {size_mb:.2f} MB")


if __name__ == '__main__':
    try:
        # 测试数据库连接
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) as count FROM dishes")
                dish_count = cursor.fetchone()['count']
                cursor.execute("SELECT COUNT(*) as count FROM users")
                user_count = cursor.fetchone()['count']
        
        print("=" * 60)
        print(f"🚀 服务器启动成功")
        print(f"📍 本地访问: http://127.0.0.1:{PORT}")
        print(f"📍 Android模拟器访问: http://10.0.2.2:{PORT}")
        print(f"📍 局域网访问: http://<本机IP>:{PORT}")
        print(f"⏰ 启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📊 数据库已连接，加载 {dish_count} 个菜品，{user_count} 个用户")
        print(f"🔐 用户认证功能已启用（JWT + MySQL）")
        print(f"📋 用户画像使用新表结构（4张表）")
        print(f"🔧 代码已模块化，便于维护和扩展")
        print(f"📦 最大上传大小: 10MB (支持5MB原始图片)")
        print("=" * 60)

        # 启动服务器，增加请求限制配置
        from werkzeug.serving import run_simple
        run_simple(
            HOST, 
            PORT, 
            app, 
            use_debugger=True, 
            use_reloader=True,
            threaded=True
        )
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        print("请检查MySQL数据库是否正在运行，以及配置是否正确")
