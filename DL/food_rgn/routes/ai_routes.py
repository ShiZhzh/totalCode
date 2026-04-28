"""
AI 智能推荐路由（基于 DeepSeek）
使用模型: deepseek-chat (DeepSeek-V3.2 非思考模式)
API文档: https://api-docs.deepseek.com/zh-cn/quick_start/pricing
定价: 输入 ¥1/百万tokens, 输出 ¥2/百万tokens
"""
from flask import Blueprint, request, jsonify
from services.deepseek_service import get_dishes_by_ingredient, get_dish_nutrition_analysis, get_dishes_by_type
from database.user_profile_dao import get_user_profile_from_db
from utils.common import verify_token
from config import DEEPSEEK_API_KEY
import requests
import json
import time
from datetime import datetime
from database.goal_dao import get_user_goal
from database.schedule_dao import get_schedules_by_date
from database.db_connection import get_db_connection
from services.agent_orchestrator import AgentRuntimeOptions, HealthAgentOrchestrator
import re

ai_bp = Blueprint('ai', __name__, url_prefix='/api/ai')
_chat_orchestrator = HealthAgentOrchestrator(runtime_options=AgentRuntimeOptions(enable_db_logs=True))


def _extract_primary_question(message: str) -> str:
    raw = str(message or "").strip()
    if not raw:
        return ""
    pattern = re.compile(r"(?:用户问题|user\s*question|question)\s*[:：]\s*(.+)$", flags=re.IGNORECASE | re.DOTALL)
    matches = list(pattern.finditer(raw))
    if not matches:
        return raw
    candidate = matches[-1].group(1).strip()
    if "\n" in candidate:
        lines = [line.strip() for line in candidate.splitlines() if line.strip()]
        if lines:
            return lines[-1]
    return candidate or raw


def _chat_intent(message: str) -> str:
    q = _extract_primary_question(message)
    if not q:
        return "small_talk"
    compact = re.sub(r"[\s\.,!?，。！？、:：;；~～`'\"“”‘’\-_/\\]+", "", q.lower())
    if any(token in compact for token in ("你好", "您好", "哈喽", "hi", "hello", "thanks", "谢谢", "thx")):
        return "small_talk"
    if any(
        token in compact
        for token in ("推荐点吃的", "推荐吃", "吃什么", "推荐点", "点什么吃", "recommend", "suggest", "whattoeat")
    ):
        return "recommend_food"
    return "health_query"


def _local_recommend_dishes(limit: int = 4) -> list[dict]:
    fallback = [
        {"dish_name": "清蒸鲈鱼", "calories_per_100g": 115.5},
        {"dish_name": "清炒菠菜", "calories_per_100g": 42.1},
        {"dish_name": "白菜豆腐锅", "calories_per_100g": 35.0},
        {"dish_name": "西红柿鸡蛋", "calories_per_100g": 90.0},
    ]
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                sql = """
                    SELECT dish_name, calories_per_100g
                    FROM dishes
                    WHERE calories_per_100g > 0
                      AND calories_per_100g <= 260
                    ORDER BY
                      CASE
                        WHEN dish_name REGEXP '蒸|炖|清炒|西兰花|菠菜|豆腐|鱼|鸡蛋|汤|白菜|番茄'
                        THEN 0 ELSE 1
                      END,
                      calories_per_100g ASC
                    LIMIT %s
                """
                cursor.execute(sql, (max(limit * 2, 10),))
                rows = cursor.fetchall()
        out = []
        seen = set()
        for row in rows:
            name = str(row.get("dish_name") or "").strip()
            if not name or name in seen:
                continue
            seen.add(name)
            out.append(
                {
                    "dish_name": name,
                    "calories_per_100g": round(float(row.get("calories_per_100g") or 0), 1),
                }
            )
            if len(out) >= limit:
                break
        return out if out else fallback[:limit]
    except Exception:
        return fallback[:limit]


def _build_local_chat_reply(message: str) -> str:
    q = _extract_primary_question(message)
    intent = _chat_intent(q)
    if intent == "small_talk":
        return "你好呀，我是你的健康助手，我在。你可以直接说想吃什么、或者让我帮你推荐几道。"
    if intent == "recommend_food":
        dishes = _local_recommend_dishes(limit=4)
        dish_text = "、".join(f"{d['dish_name']}({d['calories_per_100g']}kcal/100g)" for d in dishes)
        return f"可以呀，我是你的健康助手，先给你几道相对轻负担的：{dish_text}。你说下偏肉还是偏素，我再给你精简到2道。"
    return (
        "我是你的健康助手，我先给你一个实用版本：下一餐优先选清蒸/炖煮+蔬菜，主食半份，"
        "酱料少一点。你把候选菜名发我，我可以马上帮你二选一。"
    )


@ai_bp.route('/recommendByIngredient', methods=['POST'])
def recommend_by_ingredient():
    """
    根据食材智能推荐菜品和制作方法
    """
    start_time = time.time()
    try:
        ingredient = request.form.get('ingredient', '').strip()
        user_id = request.form.get('userId', '').strip()
        user_note = request.form.get('userNote', '').strip()
        
        print(f"\n{'='*60}")
        print(f"[AI推荐] 开始处理食材推荐请求")
        print(f"  食材: {ingredient}")
        print(f"  用户ID: {user_id or 'guest'}")
        print(f"  用户备注: {user_note or '无'}")
        
        if not ingredient:
            print(f"  ❌ 错误: 缺少食材名称")
            return jsonify({'success': False, 'error': '请输入食材名称'}), 400
        
        if user_note and len(user_note) > 100:
            print(f"  ❌ 错误: 用户备注超过100字")
            return jsonify({'success': False, 'error': '用户备注不能超过100字'}), 400
        
        # 从数据库获取用户画像
        user_profile = None
        if user_id:
            print(f"  🔍 正在查询用户画像...")
            user_profile = get_user_profile_from_db(user_id)
            if user_profile:
                print(f"  ✅ 用户画像已加载:")
                print(f"     - 性别: {user_profile.get('基础信息', {}).get('性别')}")
                print(f"     - 年龄: {user_profile.get('基础信息', {}).get('年龄')}")
                print(f"     - BMI: {user_profile.get('基础信息', {}).get('BMI')}")
                diseases = [d['标签名'] for d in user_profile.get('核心标签', {}).get('疾病标签', [])]
                if diseases:
                    print(f"     - 疾病: {', '.join(diseases)}")
            else:
                print(f"  ⚠️  未找到用户画像")
        
        # 调用 DeepSeek API
        print(f"  🤖 正在调用DeepSeek API...")
        api_start = time.time()
        dishes = get_dishes_by_ingredient(ingredient, user_profile, user_note)
        api_time = time.time() - api_start
        print(f"  ✅ API调用成功 (耗时: {api_time:.2f}秒)")
        print(f"  📋 推荐菜品数量: {len(dishes)}")
        
        for i, dish in enumerate(dishes, 1):
            print(f"     {i}. {dish.get('dishName')} - {dish.get('difficulty', '未知')}难度, {dish.get('cookingTime', '?')}分钟")
        
        total_time = time.time() - start_time
        print(f"  ⏱️  总耗时: {total_time:.2f}秒")
        print(f"{'='*60}\n")
        
        return jsonify({
            'success': True,
            'ingredient': ingredient,
            'userId': user_id or 'guest',
            'userNote': user_note or '',
            'recommendCount': len(dishes),
            'dishes': dishes,
            'personalized': user_profile is not None,
            'debug': {
                'apiResponseTime': round(api_time, 2),
                'totalTime': round(total_time, 2),
                'hasUserProfile': user_profile is not None
            }
        })
        
    except Exception as e:
        error_time = time.time() - start_time
        print(f"  ❌ 错误: {str(e)}")
        print(f"  ⏱️  错误发生时间: {error_time:.2f}秒")
        print(f"{'='*60}\n")
        return jsonify({
            'success': False, 
            'error': str(e),
            'debug': {
                'errorTime': round(error_time, 2)
            }
        }), 500


@ai_bp.route('/recommendByType', methods=['POST'])
def recommend_by_type():
    """
    根据菜品类型智能推荐菜品
    """
    start_time = time.time()
    try:
        dish_type = request.form.get('dishType', '').strip()
        user_id = request.form.get('userId', '').strip()
        user_note = request.form.get('userNote', '').strip()
        
        print(f"\n{'='*60}")
        print(f"[AI推荐] 开始处理类型推荐请求")
        print(f"  菜品类型: {dish_type}")
        print(f"  用户ID: {user_id or 'guest'}")
        print(f"  用户备注: {user_note or '无'}")
        
        if not dish_type:
            print(f"  ❌ 错误: 缺少菜品类型")
            return jsonify({'success': False, 'error': '请输入菜品类型'}), 400
        
        if user_note and len(user_note) > 100:
            print(f"  ❌ 错误: 用户备注超过100字")
            return jsonify({'success': False, 'error': '用户备注不能超过100字'}), 400
        
        # 从数据库获取用户画像
        user_profile = None
        if user_id:
            print(f"  🔍 正在查询用户画像...")
            user_profile = get_user_profile_from_db(user_id)
            if user_profile:
                print(f"  ✅ 用户画像已加载")
            else:
                print(f"  ⚠️  未找到用户画像")
        
        # 调用 DeepSeek API
        print(f"  🤖 正在调用DeepSeek API...")
        api_start = time.time()
        dishes = get_dishes_by_type(dish_type, user_profile, user_note)
        api_time = time.time() - api_start
        print(f"  ✅ API调用成功 (耗时: {api_time:.2f}秒)")
        print(f"  📋 推荐菜品数量: {len(dishes)}")
        
        for i, dish in enumerate(dishes, 1):
            print(f"     {i}. {dish.get('dishName')} - 蛋白质{dish.get('protein', '?')}g, 纤维{dish.get('fiber', '?')}g")
        
        total_time = time.time() - start_time
        print(f"  ⏱️  总耗时: {total_time:.2f}秒")
        print(f"{'='*60}\n")
        
        return jsonify({
            'success': True,
            'dishType': dish_type,
            'userId': user_id or 'guest',
            'userNote': user_note or '',
            'recommendCount': len(dishes),
            'dishes': dishes,
            'personalized': user_profile is not None,
            'debug': {
                'apiResponseTime': round(api_time, 2),
                'totalTime': round(total_time, 2),
                'hasUserProfile': user_profile is not None
            }
        })
        
    except Exception as e:
        error_time = time.time() - start_time
        print(f"  ❌ 错误: {str(e)}")
        print(f"  ⏱️  错误发生时间: {error_time:.2f}秒")
        print(f"{'='*60}\n")
        return jsonify({
            'success': False, 
            'error': str(e),
            'debug': {
                'errorTime': round(error_time, 2)
            }
        }), 500


@ai_bp.route('/analyzeDishNutrition', methods=['GET'])
def analyze_dish_nutrition():
    """
    分析菜品营养成分
    """
    start_time = time.time()
    try:
        dish_name = request.args.get('dishName', '').strip()
        
        print(f"\n{'='*60}")
        print(f"[营养分析] 开始处理请求")
        print(f"  菜品名称: {dish_name}")
        
        if not dish_name:
            print(f"  ❌ 错误: 缺少菜品名称")
            return jsonify({'success': False, 'error': '请提供菜品名称'}), 400
        
        print(f"  🤖 正在调用DeepSeek API...")
        api_start = time.time()
        nutrition = get_dish_nutrition_analysis(dish_name)
        api_time = time.time() - api_start
        
        if not nutrition:
            print(f"  ❌ API调用失败")
            return jsonify({
                'success': False,
                'error': '营养分析失败，请稍后重试'
            }), 500
        
        print(f"  ✅ API调用成功 (耗时: {api_time:.2f}秒)")
        print(f"  📊 营养信息:")
        print(f"     - 热量: {nutrition.get('calories')} kcal/100g")
        print(f"     - 蛋白质: {nutrition.get('protein')} g")
        print(f"     - 健康评分: {nutrition.get('healthScore')}")
        
        total_time = time.time() - start_time
        print(f"  ⏱️  总耗时: {total_time:.2f}秒")
        print(f"{'='*60}\n")
        
        return jsonify({
            'success': True,
            'dishName': dish_name,
            'nutrition': nutrition,
            'debug': {
                'apiResponseTime': round(api_time, 2),
                'totalTime': round(total_time, 2)
            }
        })
        
    except Exception as e:
        error_time = time.time() - start_time
        print(f"  ❌ 错误: {str(e)}")
        print(f"  ⏱️  错误发生时间: {error_time:.2f}秒")
        print(f"{'='*60}\n")
        return jsonify({
            'success': False, 
            'error': str(e),
            'debug': {
                'errorTime': round(error_time, 2)
            }
        }), 500


@ai_bp.route('/chatWithNutritionist', methods=['POST'])
def chat_with_nutritionist():
    """
    与AI营养师对话
    """
    start_time = time.time()
    try:
        message = request.form.get('message', '').strip()
        user_id = request.form.get('userId', '').strip()
        
        print(f"\n{'='*60}")
        print(f"[AI对话] 开始处理请求")
        print(f"  模型: deepseek-chat (DeepSeek-V3.2)")
        print(f"  用户问题: {message[:50]}...")
        print(f"  用户ID: {user_id or 'guest'}")
        
        if not message:
            print(f"  ❌ 错误: 缺少问题")
            return jsonify({'success': False, 'error': '请输入问题'}), 400

        normalized_message = _extract_primary_question(message)
        print(f"  🤖 正在调用统一 Agent 编排器...")
        ai_start = time.time()
        orchestrator_user_id = user_id or "guest"
        result = _chat_orchestrator.run_chat(
            user_id=orchestrator_user_id,
            user_message=normalized_message,
            scene="chat",
        )
        ai_time = time.time() - ai_start
        total_time = time.time() - start_time
        reply = str(result.get("answer") or "").strip()
        query_info = result.get("queryInfo", {}) if isinstance(result, dict) else {}

        print(f"  ✅ Agent 编排完成 (耗时: {ai_time:.2f}秒)")
        print(f"  💬 回复长度: {len(reply)} 字符")
        print(f"  🧠 过程摘要: {str(query_info.get('planSummary') or '')[:120]}")
        print(f"  🧰 选用工具: {query_info.get('selectedTools', [])}")
        print(f"  🗣️ AI回答: {reply[:300]}")
        print(f"  ⏱️  总耗时: {total_time:.2f}秒")
        print(f"{'='*60}\n")

        return jsonify(
            {
                'success': True,
                'message': normalized_message,
                'reply': reply,
                'personalized': bool(user_id),
                'debug': {
                    'apiResponseTime': round(ai_time, 2),
                    'totalTime': round(total_time, 2),
                    'mode': 'agent_orchestrator',
                    'riskLevel': result.get('riskLevel', ''),
                    'toolsUsed': result.get('toolsUsed', []),
                    'sources': result.get('sources', []),
                    'traceId': result.get('traceId', ''),
                    'queryInfo': query_info,
                },
            }
        )
            
    except requests.exceptions.Timeout:
        error_time = time.time() - start_time
        print(f"  ❌ 请求超时 (耗时: {error_time:.2f}秒)")
        print(f"{'='*60}\n")
        return jsonify({
            'success': True,
            'message': _extract_primary_question(request.form.get('message', '').strip()),
            'reply': _build_local_chat_reply(request.form.get('message', '').strip()),
            'personalized': False,
            'debug': {'errorTime': round(error_time, 2), 'mode': 'timeout_local_rule'}
        })
    except Exception as e:
        error_time = time.time() - start_time
        print(f"  ❌ 错误: {str(e)}")
        print(f"  ⏱️  错误发生时间: {error_time:.2f}秒")
        print(f"{'='*60}\n")
        return jsonify({
            'success': True,
            'message': _extract_primary_question(request.form.get('message', '').strip()),
            'reply': _build_local_chat_reply(request.form.get('message', '').strip()),
            'personalized': False,
            'debug': {'errorTime': round(error_time, 2), 'mode': 'exception_local_rule'}
        })


@ai_bp.route('/getDietPlan', methods=['GET'])
def get_diet_plan():
    """
    根据用户画像生成个性化饮食计划
    """
    start_time = time.time()
    try:
        user_id = request.args.get('userId', '').strip()
        days = int(request.args.get('days', 7))
        
        print(f"\n{'='*60}")
        print(f"[饮食计划] 开始处理请求")
        print(f"  用户ID: {user_id}")
        print(f"  天数: {days}")
        
        if not user_id:
            print(f"  ❌ 错误: 缺少用户ID")
            return jsonify({'success': False, 'error': '请提供用户ID'}), 400
        
        # 从数据库获取用户画像
        print(f"  🔍 正在查询用户画像...")
        profile = get_user_profile_from_db(user_id)
        if not profile:
            print(f"  ❌ 未找到用户信息")
            return jsonify({'success': False, 'error': '未找到用户信息'}), 404
        
        base_info = profile.get("基础信息", {})
        core_tags = profile.get("核心标签", {})
        
        print(f"  ✅ 用户画像已加载:")
        print(f"     - 性别: {base_info['性别']}, 年龄: {base_info['年龄']}, BMI: {base_info['BMI']}")
        
        # 构建用户特征描述
        user_desc = f"{base_info['性别']}，{base_info['年龄']}岁，BMI {base_info['BMI']}"
        
        diseases = [d["标签名"] for d in core_tags.get("疾病标签", [])]
        if diseases:
            user_desc += f"，患有{'/'.join(diseases)}"
            print(f"     - 疾病: {', '.join(diseases)}")
        
        body_tag = core_tags.get("身体状态标签", {})
        if body_tag:
            user_desc += f"，身体状态为{body_tag.get('标签名', '正常')}"
            print(f"     - 身体状态: {body_tag.get('标签名', '正常')}")
        
        taste_tags = [t["标签名"] for t in core_tags.get("饮食偏好标签", [])]
        if taste_tags:
            user_desc += f"，口味偏好{'/'.join(taste_tags)}"
            print(f"     - 饮食偏好: {', '.join(taste_tags)}")
        
        # 调用 DeepSeek API
        print(f"  🤖 正在调用DeepSeek API生成{days}天饮食计划...")
        print(f"  📦 模型: deepseek-chat (DeepSeek-V3.2)")
        api_start = time.time()
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}"
        }
        
        prompt = f"""请为用户制定{days}天的健康饮食计划。

用户信息：{user_desc}

要求：
1. 每天包含早餐、午餐、晚餐建议
2. 考虑用户的健康状况和口味偏好
3. 提供简要的营养说明
4. 返回JSON格式

返回格式：
{{
  "days": [
    {{
      "day": 1,
      "breakfast": "具体菜品",
      "lunch": "具体菜品",
      "dinner": "具体菜品",
      "nutrition": "营养说明"
    }}
  ]
}}"""
        
        data = {
            "model": "deepseek-chat",  # 使用 DeepSeek-V3.2
            "messages": [
                {"role": "system", "content": "你是一个专业的营养师，擅长制定个性化饮食计划。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 2000
        }
        
        response = requests.post(
            "https://api.deepseek.com/v1/chat/completions",
            headers=headers,
            json=data,
            timeout=30
        )
        
        api_time = time.time() - api_start
        print(f"  📥 响应状态: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            content = result["choices"][0]["message"]["content"].strip()
            
            tokens_used = result.get("usage", {})
            total_tokens = tokens_used.get('total_tokens', 0)
            total_cost = (tokens_used.get("prompt_tokens", 0) / 1000000) * 1 + (tokens_used.get("completion_tokens", 0) / 1000000) * 2
            
            print(f"  ✅ API调用成功 (耗时: {api_time:.2f}秒)")
            print(f"  📊 Token使用: {total_tokens}")
            print(f"  💰 成本: ¥{total_cost:.6f}")
            
            # 提取 JSON
            json_start = content.find('{')
            json_end = content.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                content = content[json_start:json_end]
            
            diet_plan = json.loads(content)
            print(f"  📋 生成计划: {len(diet_plan.get('days', []))} 天")
            
            total_time = time.time() - start_time
            print(f"  ⏱️  总耗时: {total_time:.2f}秒")
            print(f"{'='*60}\n")
            
            return jsonify({
                'success': True,
                'userId': user_id,
                'days': days,
                'dietPlan': diet_plan,
                'userProfile': {
                    'gender': base_info['性别'],
                    'age': base_info['年龄'],
                    'bmi': base_info['BMI'],
                    'diseases': diseases,
                    'bodyStatus': body_tag.get('标签名', '正常'),
                    'tastePreferences': taste_tags
                },
                'debug': {
                    'apiResponseTime': round(api_time, 2),
                    'totalTime': round(total_time, 2),
                    'tokensUsed': tokens_used,
                    'cost': round(total_cost, 6)
                }
            })
        else:
            error_body = response.text
            print(f"  ❌ API调用失败: {error_body[:200]}")
            return jsonify({
                'success': False,
                'error': 'AI服务暂时不可用',
                'debug': {
                    'statusCode': response.status_code,
                    'errorBody': error_body[:200]
                }
            }), 500
            
    except Exception as e:
        error_time = time.time() - start_time
        print(f"  ❌ 错误: {str(e)}")
        print(f"  ⏱️  错误发生时间: {error_time:.2f}秒")
        print(f"{'='*60}\n")
        return jsonify({
            'success': False, 
            'error': str(e),
            'debug': {'errorTime': round(error_time, 2)}
        }), 500


@ai_bp.route('/getDietRecommend', methods=['GET'])
def get_diet_recommend():
    """
    获取智能餐饮推荐(HealthManagementActivity使用)
    基于 DeepSeek AI，结合用户画像、长期目标、今日日程进行推荐
    """
    start_time = time.time()
    try:
        user_id = request.args.get('userId', '')
        
        if not user_id:
            return jsonify({'success': False, 'error': '缺少用户ID'}), 400
        
        print(f"\n{'='*60}")
        print(f"[智能餐饮推荐] 开始处理请求")
        print(f"  用户ID: {user_id}")
        
        # 1. 获取用户画像
        print(f"  🔍 正在获取用户画像...")
        user_profile = get_user_profile_from_db(user_id)
        if not user_profile:
            print(f"  ⚠️  未找到用户画像，使用基础推荐")
            return get_basic_recommend(user_id)
        
        base_info = user_profile.get("基础信息", {})
        core_tags = user_profile.get("核心标签", {})
        print(f"  ✅ 用户画像已加载: {base_info.get('性别')}, {base_info.get('年龄')}岁, BMI {base_info.get('BMI')}")
        
        # 2. 获取长期目标
        print(f"  🎯 正在获取用户目标...")
        user_goal = get_user_goal(user_id)
        goal_info = None
        if user_goal:
            goal_info = {
                'targetWeight': float(user_goal['target_weight']),
                'nutritionPlan': user_goal['nutrition_plan'],
                'planDesc': user_goal.get('plan_desc', '')
            }
            print(f"  ✅ 用户目标: {goal_info['nutritionPlan']}, 目标体重 {goal_info['targetWeight']}kg")
        else:
            print(f"  ⚠️  未设置用户目标")
        
        # 3. 获取今日日程
        print(f"  📅 正在获取今日日程...")
        today = datetime.now().strftime('%Y-%m-%d')
        schedules = get_schedules_by_date(user_id, today)
        schedule_info = []
        if schedules:
            for sch in schedules:
                schedule_info.append({
                    'time': str(sch['schedule_datetime']),
                    'content': sch['schedule_content'],
                    'completed': bool(sch['is_completed'])
                })
            print(f"  ✅ 今日日程: {len(schedules)} 项")
        else:
            print(f"  ⚠️  今日暂无日程")
        
        # 4. 调用 DeepSeek AI 进行推荐
        print(f"  🤖 正在调用 DeepSeek AI...")
        api_start = time.time()
        
        from services.deepseek_service import get_diet_recommend_by_ai
        dishes, overall_reason = get_diet_recommend_by_ai(user_profile, goal_info, schedule_info)
        
        api_time = time.time() - api_start
        
        print(f"  ✅ AI推荐完成 (耗时: {api_time:.2f}秒)")
        print(f"  📋 推荐菜品数量: {len(dishes)}")
        print(f"  💡 推荐原因: {overall_reason}")
        
        for i, dish in enumerate(dishes, 1):
            print(f"     {i}. {dish.get('dishName')} - {dish.get('reason')[:30]}...")
        
        total_time = time.time() - start_time
        print(f"  ⏱️  总耗时: {total_time:.2f}秒")
        print(f"{'='*60}\n")
        
        return jsonify({
            'success': True,
            'userId': user_id,
            'recommendDishes': dishes,
            'overallReason': overall_reason,
            'personalized': True,
            'debug': {
                'apiResponseTime': round(api_time, 2),
                'totalTime': round(total_time, 2),
                'hasGoal': user_goal is not None,
                'scheduleCount': len(schedules) if schedules else 0
            }
        })

    except Exception as e:
        error_time = time.time() - start_time
        print(f"  ❌ 错误: {str(e)}")
        print(f"  ⏱️  错误发生时间: {error_time:.2f}秒")
        print(f"{'='*60}\n")
        
        # 降级处理：返回基础推荐
        return get_basic_recommend(user_id)


def get_basic_recommend(user_id):
    """基础推荐（不使用AI，作为降级方案）"""
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                sql = """
                    SELECT dish_name, calories_per_100g
                    FROM dishes
                    ORDER BY calories_per_100g ASC
                    LIMIT 5
                """
                cursor.execute(sql)
                dishes = cursor.fetchall()

        dishes_info = []
        for dish in dishes:
            dishes_info.append({
                'dishName': dish['dish_name'],
                'calorie': f"{dish['calories_per_100g']} kcal/100g",
                'cookingMethod': '详细制作方法请参考菜谱',
                'reason': '基于低热量原则推荐，适合日常饮食'
            })

        return jsonify({
            'success': True,
            'userId': user_id,
            'recommendDishes': dishes_info,
            'overallReason': '根据基础营养原则推荐低热量菜品',
            'personalized': False
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
