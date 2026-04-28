"""
DeepSeek AI 服务 - 智能菜品推荐
使用模型: deepseek-chat (DeepSeek-V3.2 非思考模式)
定价: ¥1/百万tokens (输入), ¥2/百万tokens (输出)
"""
import requests
import json
from config import DEEPSEEK_API_KEY


def get_dishes_by_ingredient(ingredient, user_profile=None, user_note=None):
    """
    根据食材和用户画像，使用 DeepSeek API 推荐菜品和制作方法
    """
    # 构建提示词
    prompt = f"请根据食材「{ingredient}」推荐3道适合的菜品。"
    
    if user_note:
        prompt += f"\n用户要求：{user_note}。"
        print(f"    💡 用户备注已添加: {user_note}")
    
    # 如果有用户画像，添加健康约束
    if user_profile:
        constraints = []
        core_tags = user_profile.get("核心标签", {})
        
        # 疾病约束
        disease_tags = core_tags.get("疾病标签", [])
        if any(d["标签名"] == "高血压" for d in disease_tags):
            constraints.append("低盐（钠含量≤500mg/100g）")
        if any(d["标签名"] == "糖尿病" for d in disease_tags):
            constraints.append("低GI（升糖指数≤55）")
        
        # 身体状态约束
        body_tag = core_tags.get("身体状态标签", {})
        if body_tag.get("标签名") in ["超重", "肥胖"]:
            constraints.append("低热量（≤200kcal/100g）")
        
        # 饮食偏好
        taste_tags = core_tags.get("饮食偏好标签", [])
        taste_prefs = [t["标签名"] for t in taste_tags]
        if taste_prefs:
            constraints.append(f"口味偏好：{'/'.join(taste_prefs)}")
        
        if constraints:
            prompt += f"\n健康要求：{', '.join(constraints)}。"
    
    prompt += """
请按以下JSON格式返回（必须严格遵守格式，不要添加任何其他文字）：
[
  {
    "dishName": "菜品名称",
    "cookingMethod": "制作方法简要概括（200字以内）",
    "calories": "预估热量（kcal/100g）",
    "sodium": "预估钠含量（mg/100g）",
    "difficulty": "制作难度（简单/中等/困难）",
    "cookingTime": "烹饪时间（分钟）"
  }
]
"""
    
    # 调用 DeepSeek API
    try:
        print(f"    📤 构建API请求...")
        print(f"       - 模型: deepseek-chat (DeepSeek-V3.2)")
        print(f"       - 食材: {ingredient}")
        print(f"       - 有用户画像: {user_profile is not None}")
        print(f"       - 有用户备注: {user_note is not None}")
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}"
        }
        
        data = {
            "model": "deepseek-chat",  # 使用 DeepSeek-V3.2 非思考模式
            "messages": [
                {"role": "system", "content": "你是一个专业的营养师和厨师，擅长根据食材推荐健康菜品。请严格按照JSON格式返回结果。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 1500
        }
        
        print(f"    🌐 发送请求到 DeepSeek API...")
        response = requests.post(
            "https://api.deepseek.com/v1/chat/completions",
            headers=headers,
            json=data,
            timeout=30
        )
        
        print(f"    📥 收到响应: HTTP {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            content = result["choices"][0]["message"]["content"].strip()
            
            # 输出 Token 使用情况（用于成本估算）
            usage = result.get("usage", {})
            prompt_tokens = usage.get("prompt_tokens", 0)
            completion_tokens = usage.get("completion_tokens", 0)
            total_tokens = usage.get("total_tokens", 0)
            
            # 计算成本（输入¥1/百万tokens，输出¥2/百万tokens）
            cost_input = (prompt_tokens / 1000000) * 1  # 人民币
            cost_output = (completion_tokens / 1000000) * 2  # 人民币
            total_cost = cost_input + cost_output
            
            print(f"    ✅ 原始响应长度: {len(content)} 字符")
            print(f"    💰 Token使用: 输入{prompt_tokens}, 输出{completion_tokens}, 总计{total_tokens}")
            print(f"    💵 本次成本: ¥{total_cost:.6f} (输入¥{cost_input:.6f} + 输出¥{cost_output:.6f})")
            print(f"    🔍 提取JSON...")
            
            # 提取 JSON 部分
            json_start = content.find('[')
            json_end = content.rfind(']') + 1
            if json_start != -1 and json_end > json_start:
                content = content[json_start:json_end]
                print(f"    ✅ JSON提取成功")
            
            dishes = json.loads(content)
            print(f"    ✅ 解析成功: {len(dishes)} 道菜品")
            return dishes[:3]
        else:
            print(f"    ❌ API调用失败: {response.status_code}")
            print(f"    📄 错误信息: {response.text[:200]}")
            return get_fallback_dishes(ingredient)
            
    except json.JSONDecodeError as e:
        print(f"    ❌ JSON解析失败: {str(e)}")
        print(f"    📄 原始内容: {content[:200] if 'content' in locals() else 'N/A'}")
        return get_fallback_dishes(ingredient)
    except requests.exceptions.Timeout:
        print(f"    ❌ 请求超时")
        return get_fallback_dishes(ingredient)
    except Exception as e:
        print(f"    ❌ DeepSeek API 调用失败: {str(e)}")
        return get_fallback_dishes(ingredient)


def get_fallback_dishes(ingredient):
    """
    当 API 调用失败时的备用推荐
    """
    print(f"    🔄 使用备用推荐方案")
    fallback_map = {
        "西红柿": [
            {"dishName": "番茄炒蛋", "cookingMethod": "西红柿切块，鸡蛋打散。热油炒蛋至半熟盛出，再炒西红柿至软烂，加糖和盐调味，倒入炒好的鸡蛋翻炒均匀即可。", "calories": "90", "sodium": "350", "difficulty": "简单", "cookingTime": "15"},
            {"dishName": "番茄鸡蛋汤", "cookingMethod": "西红柿切块，锅中烧水，水开后放入西红柿煮3分钟，倒入打散的鸡蛋液，加盐和香油调味即可。", "calories": "45", "sodium": "280", "difficulty": "简单", "cookingTime": "10"},
            {"dishName": "番茄炖牛腩", "cookingMethod": "牛腩切块焯水，西红柿切块。牛腩炖煮1小时至软烂，加入西红柿继续炖20分钟，加盐和糖调味即可。", "calories": "180", "sodium": "420", "difficulty": "中等", "cookingTime": "90"}
        ],
        "鸡蛋": [
            {"dishName": "水煮蛋", "cookingMethod": "鸡蛋冷水下锅，水开后煮8-10分钟即可。适合做早餐，营养丰富。", "calories": "155", "sodium": "140", "difficulty": "简单", "cookingTime": "10"},
            {"dishName": "鸡蛋羹", "cookingMethod": "鸡蛋打散，加1.5倍温水和少许盐搅匀，过滤气泡，蒸8分钟即可。口感细腻嫩滑。", "calories": "62", "sodium": "180", "difficulty": "简单", "cookingTime": "8"},
            {"dishName": "番茄炒蛋", "cookingMethod": "西红柿切块，鸡蛋打散。热油炒蛋至半熟盛出，再炒西红柿至软烂，倒入炒好的鸡蛋翻炒均匀。", "calories": "90", "sodium": "350", "difficulty": "简单", "cookingTime": "15"}
        ],
        "土豆": [
            {"dishName": "土豆泥", "cookingMethod": "土豆去皮切块蒸熟，压成泥状，加入牛奶、黄油、盐和胡椒粉搅拌均匀即可。", "calories": "105", "sodium": "220", "difficulty": "简单", "cookingTime": "25"},
            {"dishName": "醋溜土豆丝", "cookingMethod": "土豆切丝泡水去淀粉，热油爆香干辣椒，倒入土豆丝快速翻炒，加醋和盐调味即可。", "calories": "88", "sodium": "380", "difficulty": "中等", "cookingTime": "20"},
            {"dishName": "土豆炖牛肉", "cookingMethod": "牛肉切块焯水，土豆切块。牛肉炖煮1小时，加入土豆继续炖30分钟至软烂，加盐调味。", "calories": "145", "sodium": "400", "difficulty": "中等", "cookingTime": "100"}
        ]
    }
    
    # 查找匹配的食材
    for key in fallback_map:
        if key in ingredient:
            return fallback_map[key]
    
    # 默认推荐
    return [
        {"dishName": "清炒时蔬", "cookingMethod": "将食材洗净切段，热油爆香蒜末，倒入食材快速翻炒，加盐调味即可。保留食材的原汁原味。", "calories": "45", "sodium": "280", "difficulty": "简单", "cookingTime": "10"},
        {"dishName": "蒸煮料理", "cookingMethod": "将食材洗净切块，放入蒸锅蒸15-20分钟，淋上少许酱油和香油即可。健康低脂。", "calories": "60", "sodium": "200", "difficulty": "简单", "cookingTime": "20"},
        {"dishName": "煲汤", "cookingMethod": "食材切块，加水和姜片，大火煮开后转小火炖煮1小时，加盐调味。营养丰富。", "calories": "80", "sodium": "320", "difficulty": "简单", "cookingTime": "70"}
    ]


def get_dish_nutrition_analysis(dish_name):
    """
    使用 DeepSeek API 分析菜品的营养成分
    """
    print(f"    📤 构建营养分析请求: {dish_name}")
    print(f"    📦 模型: deepseek-chat (DeepSeek-V3.2)")
    
    prompt = f"""请分析菜品「{dish_name}」的营养成分，返回JSON格式：
{{
  "calories": "热量（kcal/100g）",
  "protein": "蛋白质（g/100g）",
  "fat": "脂肪（g/100g）",
  "carbs": "碳水化合物（g/100g）",
  "sodium": "钠含量（mg/100g）",
  "fiber": "膳食纤维（g/100g）",
  "healthScore": "健康评分（0-100）",
  "suggestion": "健康建议（50字以内）"
}}"""
    
    try:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}"
        }
        
        data = {
            "model": "deepseek-chat",  # 使用 DeepSeek-V3.2
            "messages": [
                {"role": "system", "content": "你是一个专业营养师，请准确分析菜品营养成分。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3,
            "max_tokens": 500
        }
        
        response = requests.post(
            "https://api.deepseek.com/v1/chat/completions",
            headers=headers,
            json=data,
            timeout=20
        )
        
        if response.status_code == 200:
            result = response.json()
            content = result["choices"][0]["message"]["content"].strip()
            
            # Token 使用统计
            usage = result.get("usage", {})
            total_cost = (usage.get("prompt_tokens", 0) / 1000000) * 1 + (usage.get("completion_tokens", 0) / 1000000) * 2
            print(f"    💰 Token使用: {usage.get('total_tokens', 0)}, 成本: ¥{total_cost:.6f}")
            
            # 提取 JSON
            json_start = content.find('{')
            json_end = content.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                content = content[json_start:json_end]
            
            return json.loads(content)
        else:
            return None
            
    except Exception as e:
        print(f"    营养分析失败: {str(e)}")
        return None


def get_dishes_by_type(dish_type, user_profile=None, user_note=None):
    """
    根据菜品类型和用户画像，使用 DeepSeek API 推荐菜品
    """
    # 构建提示词
    prompt = f"请推荐5道「{dish_type}」类型的健康菜品。"
    
    if user_note:
        prompt += f"\n用户要求：{user_note}。"
        print(f"    💡 用户备注已添加: {user_note}")
    
    # 如果有用户画像，添加健康约束
    if user_profile:
        constraints = []
        core_tags = user_profile.get("核心标签", {})
        
        # 疾病约束
        disease_tags = core_tags.get("疾病标签", [])
        if any(d["标签名"] == "高血压" for d in disease_tags):
            constraints.append("低盐（钠含量≤500mg/100g）")
        if any(d["标签名"] == "糖尿病" for d in disease_tags):
            constraints.append("低GI（升糖指数≤55）")
        
        # 身体状态约束
        body_tag = core_tags.get("身体状态标签", {})
        if body_tag.get("标签名") in ["超重", "肥胖"]:
            constraints.append("低热量（≤200kcal/100g）")
        
        # 饮食偏好
        taste_tags = core_tags.get("饮食偏好标签", [])
        taste_prefs = [t["标签名"] for t in taste_tags]
        if taste_prefs:
            constraints.append(f"口味偏好：{'/'.join(taste_prefs)}")
        
        if constraints:
            prompt += f"\n健康要求：{', '.join(constraints)}。"
    
    prompt += """
请按以下JSON格式返回（必须严格遵守格式，不要添加任何其他文字）：
[
  {
    "dishName": "菜品名称",
    "cookingMethod": "制作方法简要概括（200字以内）",
    "calories": "预估热量（kcal/100g）",
    "protein": "蛋白质含量（g/100g）",
    "fiber": "膳食纤维含量（g/100g）",
    "sodium": "预估钠含量（mg/100g）",
    "nutritionHighlight": "营养亮点（50字以内）",
    "difficulty": "制作难度（简单/中等/困难）",
    "cookingTime": "烹饪时间（分钟）"
  }
]
"""
    
    # 调用 DeepSeek API
    try:
        print(f"    📤 构建API请求...")
        print(f"       - 模型: deepseek-chat (DeepSeek-V3.2)")
        print(f"       - 菜品类型: {dish_type}")
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}"
        }
        
        data = {
            "model": "deepseek-chat",  # 使用 DeepSeek-V3.2
            "messages": [
                {"role": "system", "content": "你是一个专业的营养师和厨师，擅长根据营养需求推荐健康菜品。请严格按照JSON格式返回结果。"},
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
        
        if response.status_code == 200:
            result = response.json()
            content = result["choices"][0]["message"]["content"].strip()
            
            # Token 使用统计
            usage = result.get("usage", {})
            total_cost = (usage.get("prompt_tokens", 0) / 1000000) * 1 + (usage.get("completion_tokens", 0) / 1000000) * 2
            print(f"    💰 Token使用: {usage.get('total_tokens', 0)}, 成本: ¥{total_cost:.6f}")
            
            # 提取 JSON 部分
            json_start = content.find('[')
            json_end = content.rfind(']') + 1
            if json_start != -1 and json_end > json_start:
                content = content[json_start:json_end]
            
            dishes = json.loads(content)
            print(f"    ✅ 解析成功: {len(dishes)} 道菜品")
            return dishes[:5]
        else:
            print(f"    ❌ API调用失败: {response.status_code}")
            print(f"    📄 错误信息: {response.text[:200]}")
            return get_fallback_dishes_by_type(dish_type)
            
    except Exception as e:
        print(f"    ❌ DeepSeek API 调用失败: {str(e)}")
        return get_fallback_dishes_by_type(dish_type)


def get_fallback_dishes_by_type(dish_type):
    """
    当 API 调用失败时的备用推荐
    """
    print(f"    🔄 使用备用推荐方案")
    fallback_map = {
        "高蛋白": [
            {"dishName": "清蒸鸡胸肉", "cookingMethod": "鸡胸肉切片，加姜片和料酒腌制10分钟，蒸15分钟即可。高蛋白低脂肪，适合健身人群。", "calories": "165", "protein": "31.0", "fiber": "0", "sodium": "75", "nutritionHighlight": "蛋白质含量高达31g/100g，脂肪仅3.6g", "difficulty": "简单", "cookingTime": "25"},
            {"dishName": "水煮虾", "cookingMethod": "虾洗净，水开后放入虾煮3分钟变红即可捞出，蘸酱油或醋食用。高蛋白低热量。", "calories": "93", "protein": "18.0", "fiber": "0", "sodium": "165", "nutritionHighlight": "富含优质蛋白质和微量元素", "difficulty": "简单", "cookingTime": "5"},
            {"dishName": "豆腐炒鸡蛋", "cookingMethod": "豆腐切块，鸡蛋打散。热油炒蛋至半熟，加入豆腐翻炒，加盐调味。双重蛋白质来源。", "calories": "120", "protein": "12.5", "fiber": "0.5", "sodium": "280", "nutritionHighlight": "植物蛋白和动物蛋白完美搭配", "difficulty": "简单", "cookingTime": "10"},
            {"dishName": "清炖牛肉", "cookingMethod": "牛肉切块焯水，加姜片和料酒炖煮2小时至软烂，加盐调味。高蛋白高铁。", "calories": "250", "protein": "26.0", "fiber": "0", "sodium": "55", "nutritionHighlight": "富含血红素铁和优质蛋白", "difficulty": "中等", "cookingTime": "130"},
            {"dishName": "三文鱼刺身", "cookingMethod": "新鲜三文鱼切片，配芥末和酱油食用。富含Omega-3和优质蛋白。", "calories": "208", "protein": "20.0", "fiber": "0", "sodium": "59", "nutritionHighlight": "Omega-3脂肪酸丰富，保护心血管", "difficulty": "简单", "cookingTime": "5"}
        ],
        "高纤维": [
            {"dishName": "麦片粥", "cookingMethod": "燕麦片加水煮10分钟，可加牛奶和水果。富含可溶性膳食纤维，降低胆固醇。", "calories": "389", "protein": "13.0", "fiber": "10.6", "sodium": "2", "nutritionHighlight": "膳食纤维含量10.6g/100g，促进肠道健康", "difficulty": "简单", "cookingTime": "10"},
            {"dishName": "凉拌芹菜", "cookingMethod": "芹菜切段焯水，加蒜末、醋、香油拌匀。高纤维低热量，促进消化。", "calories": "16", "protein": "0.7", "fiber": "1.6", "sodium": "80", "nutritionHighlight": "富含膳食纤维，帮助降血压", "difficulty": "简单", "cookingTime": "8"},
            {"dishName": "糙米饭", "cookingMethod": "糙米浸泡2小时后煮熟，口感有嚼劲。富含B族维生素和膳食纤维。", "calories": "111", "protein": "2.6", "fiber": "1.8", "sodium": "5", "nutritionHighlight": "保留米糠层，纤维含量是白米3倍", "difficulty": "简单", "cookingTime": "35"},
            {"dishName": "菠菜拌豆干", "cookingMethod": "菠菜焯水切段，豆干切丝，加芝麻酱拌匀。高纤维高钙。", "calories": "80", "protein": "8.0", "fiber": "2.5", "sodium": "350", "nutritionHighlight": "铁和膳食纤维双丰富", "difficulty": "简单", "cookingTime": "10"},
            {"dishName": "红薯", "cookingMethod": "红薯洗净蒸30分钟即可。富含膳食纤维和β-胡萝卜素。", "calories": "86", "protein": "1.6", "fiber": "3.0", "sodium": "55", "nutritionHighlight": "通便效果显著，适合便秘人群", "difficulty": "简单", "cookingTime": "30"}
        ],
        "低脂": [
            {"dishName": "清蒸鲈鱼", "cookingMethod": "鲈鱼去鳞内脏，加姜片蒸8分钟，淋少许酱油和葱油。低脂高蛋白。", "calories": "105", "protein": "18.6", "fiber": "0", "sodium": "75", "nutritionHighlight": "脂肪含量仅3.1g/100g", "difficulty": "中等", "cookingTime": "15"},
            {"dishName": "水煮西兰花", "cookingMethod": "西兰花切小朵，沸水煮3分钟，加少许橄榄油和盐。超低脂肪。", "calories": "34", "protein": "2.8", "fiber": "2.6", "sodium": "33", "nutritionHighlight": "几乎零脂肪，富含维生素C", "difficulty": "简单", "cookingTime": "5"},
            {"dishName": "凉拌黄瓜", "cookingMethod": "黄瓜切片，加蒜末、醋、少许糖拌匀。低热量低脂。", "calories": "15", "protein": "0.7", "fiber": "0.5", "sodium": "2", "nutritionHighlight": "脂肪含量0.1g，适合减脂", "difficulty": "简单", "cookingTime": "5"},
            {"dishName": "清炒油麦菜", "cookingMethod": "油麦菜洗净切段，热油快速翻炒1分钟，加盐即可。极低脂。", "calories": "15", "protein": "1.4", "fiber": "0.6", "sodium": "80", "nutritionHighlight": "脂肪含量几乎为零", "difficulty": "简单", "cookingTime": "3"},
            {"dishName": "紫菜蛋花汤", "cookingMethod": "水开后放紫菜，倒入蛋液，加盐和香油。低脂营养。", "calories": "50", "protein": "5.5", "fiber": "1.2", "sodium": "450", "nutritionHighlight": "低脂高碘，保护甲状腺", "difficulty": "简单", "cookingTime": "5"}
        ],
        "低卡": [
            {"dishName": "凉拌海带丝", "cookingMethod": "海带丝泡发煮5分钟，加蒜末、醋、香油拌匀。超低热量。", "calories": "13", "protein": "0.9", "fiber": "0.5", "sodium": "350", "nutritionHighlight": "仅13kcal/100g，富含碘", "difficulty": "简单", "cookingTime": "10"},
            {"dishName": "白灼生菜", "cookingMethod": "生菜洗净，沸水焯30秒捞出，淋蚝油即可。极低热量。", "calories": "15", "protein": "1.3", "fiber": "1.1", "sodium": "45", "nutritionHighlight": "热量极低，水分充足", "difficulty": "简单", "cookingTime": "2"},
            {"dishName": "凉拌木耳", "cookingMethod": "黑木耳泡发煮3分钟，加蒜末、醋、辣椒油拌匀。低卡高纤维。", "calories": "25", "protein": "1.5", "fiber": "2.6", "sodium": "150", "nutritionHighlight": "低热量且有清肺作用", "difficulty": "简单", "cookingTime": "8"},
            {"dishName": "冬瓜汤", "cookingMethod": "冬瓜切块煮15分钟，加盐和葱花。利尿消肿，超低热量。", "calories": "11", "protein": "0.4", "fiber": "0.7", "sodium": "1", "nutritionHighlight": "96%是水分，仅11kcal", "difficulty": "简单", "cookingTime": "15"},
            {"dishName": "凉拌苦瓜", "cookingMethod": "苦瓜切片焯水去苦味，加蒜末、醋拌匀。清热解毒，低热量。", "calories": "19", "protein": "1.0", "fiber": "1.4", "sodium": "2", "nutritionHighlight": "降血糖，热量极低", "difficulty": "简单", "cookingTime": "8"}
        ]
    }
    
    # 查找匹配的类型
    for key in fallback_map:
        if key in dish_type:
            return fallback_map[key]
    
    # 默认推荐（健康类）
    return [
        {"dishName": "清炒时蔬", "cookingMethod": "多种蔬菜混合快炒，保留营养。", "calories": "45", "protein": "2.0", "fiber": "2.5", "sodium": "280", "nutritionHighlight": "营养均衡，富含维生素", "difficulty": "简单", "cookingTime": "10"},
        {"dishName": "蒸煮料理", "cookingMethod": "食材蒸煮，健康低脂。", "calories": "60", "protein": "5.0", "fiber": "1.8", "sodium": "200", "nutritionHighlight": "保留食材营养", "difficulty": "简单", "cookingTime": "20"},
        {"dishName": "煲汤", "cookingMethod": "食材炖煮1小时，营养丰富。", "calories": "80", "protein": "8.0", "fiber": "1.0", "sodium": "320", "nutritionHighlight": "温补滋养", "difficulty": "简单", "cookingTime": "70"}
    ]


def get_diet_recommend_by_ai(user_profile, goal_info=None, schedule_info=None):
    """
    基于用户画像、目标和日程，使用 DeepSeek AI 推荐餐饮
    
    Args:
        user_profile: 用户画像（基础信息 + 核心标签）
        goal_info: 长期目标（目标体重、营养计划）
        schedule_info: 今日日程（时间安排）
    
    Returns:
        tuple: (推荐的菜品列表, 整体推荐原因)
    """
    print(f"    {'='*50}")
    print(f"    [DeepSeek推荐] 开始构建推荐请求")
    
    # 构建用户特征描述（精简版，控制token）
    base_info = user_profile.get("基础信息", {})
    core_tags = user_profile.get("核心标签", {})
    
    user_desc = f"{base_info.get('性别')}，{base_info.get('年龄')}岁，BMI {base_info.get('BMI')}"
    print(f"    👤 基础信息: {user_desc}")
    
    # 疾病信息
    diseases = [d["标签名"] for d in core_tags.get("疾病标签", [])]
    if diseases:
        user_desc += f"，患有{'/'.join(diseases)}"
        print(f"    🏥 疾病信息: {', '.join(diseases)}")
    
    # 身体状态
    body_tag = core_tags.get("身体状态标签", {})
    if body_tag:
        body_status = body_tag.get('标签名')
        user_desc += f"，{body_status}"
        print(f"    🏋️  身体状态: {body_status}")
    
    # 饮食偏好
    taste_tags = [t["标签名"] for t in core_tags.get("饮食偏好标签", [])]
    if taste_tags:
        user_desc += f"，喜{'/'.join(taste_tags)}"
        print(f"    👅 饮食偏好: {', '.join(taste_tags)}")
    
    # 构建提示词（控制长度）
    prompt = f"用户：{user_desc}\n"
    
    # 添加目标信息
    goal_desc = ""
    if goal_info:
        current_weight = base_info.get('体重(kg)', 0)
        target_weight = goal_info.get('targetWeight', 0)
        weight_diff = target_weight - current_weight
        direction = "减重" if weight_diff < 0 else ("增重" if weight_diff > 0 else "维持")
        goal_desc = f"{direction}{abs(weight_diff):.1f}kg，{goal_info.get('nutritionPlan')}"
        prompt += f"目标：{goal_desc}\n"
        print(f"    🎯 用户目标: {goal_desc}")
    else:
        print(f"    🎯 用户目标: 未设置")
    
    # 添加日程信息（只显示未完成的）
    schedule_desc = ""
    if schedule_info:
        pending = [s for s in schedule_info if not s.get('completed')]
        if pending:
            schedule_times = [s['time'].split()[1][:5] if ' ' in s['time'] else '' for s in pending[:3]]
            schedule_desc = f"{', '.join([t for t in schedule_times if t])}"
            prompt += f"今日日程：{schedule_desc}\n"
            print(f"    📅 今日日程: {len(pending)} 项待办 ({schedule_desc})")
        else:
            print(f"    📅 今日日程: 全部已完成")
    else:
        print(f"    📅 今日日程: 无")
    
    prompt += """
请推荐5道适合的菜品，要求：
1. 考虑健康状况和目标
2. 营养均衡
3. 制作方法简单（30字内）
4. 推荐原因说明考虑的因素（50字内)

JSON格式：
[{"dishName":"菜名","calorie":"热量 kcal/100g","cookingMethod":"简要步骤","reason":"推荐原因，说明考虑了什么因素"}]
"""
    
    print(f"    📝 Prompt长度: {len(prompt)} 字符")
    
    # 调用 DeepSeek API
    try:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}"
        }
        
        data = {
            "model": "deepseek-chat",  # DeepSeek-V3.2
            "messages": [
                {"role": "system", "content": "你是营养师，擅长简洁推荐。严格返回JSON，制作方法不超过30字，推荐原因不超过50字且必须说明考虑了哪些因素（如身体情况、目标、日程等）。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.6,
            "max_tokens": 1000
        }
        
        print(f"    🌐 发送请求到 DeepSeek API...")
        print(f"       - Model: {data['model']}")
        print(f"       - Temperature: {data['temperature']}")
        print(f"       - Max Tokens: {data['max_tokens']}")
        
        response = requests.post(
            "https://api.deepseek.com/v1/chat/completions",
            headers=headers,
            json=data,
            timeout=20
        )
        
        print(f"    📥 收到响应: HTTP {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            content = result["choices"][0]["message"]["content"].strip()
            
            # Token 使用统计
            usage = result.get("usage", {})
            prompt_tokens = usage.get("prompt_tokens", 0)
            completion_tokens = usage.get("completion_tokens", 0)
            total_tokens = usage.get("total_tokens", 0)
            
            # 计算成本
            cost_input = (prompt_tokens / 1000000) * 1
            cost_output = (completion_tokens / 1000000) * 2
            total_cost = cost_input + cost_output
            
            print(f"    ✅ API调用成功")
            print(f"    📊 Token使用:")
            print(f"       - Prompt Tokens: {prompt_tokens}")
            print(f"       - Completion Tokens: {completion_tokens}")
            print(f"       - Total Tokens: {total_tokens}")
            print(f"    💰 成本:")
            print(f"       - 输入成本: ¥{cost_input:.6f}")
            print(f"       - 输出成本: ¥{cost_output:.6f}")
            print(f"       - 总成本: ¥{total_cost:.6f}")
            print(f"    📄 原始响应长度: {len(content)} 字符")
            
            # 提取 JSON
            json_start = content.find('[')
            json_end = content.rfind(']') + 1
            if json_start != -1 and json_end > json_start:
                content = content[json_start:json_end]
                print(f"    ✅ JSON提取成功")
            else:
                print(f"    ⚠️  未找到JSON格式，使用全部内容")
            
            print(f"    🔍 开始解析JSON...")
            dishes = json.loads(content)
            print(f"    ✅ 解析成功: {len(dishes)} 道菜品")
            
            # 确保返回格式统一，并添加整体推荐原因
            formatted_dishes = []
            for i, dish in enumerate(dishes[:5], 1):
                dish_name = dish.get('dishName', '未知菜品')
                dish_reason = dish.get('reason', '')[:80]
                print(f"       {i}. {dish_name}")
                print(f"          理由: {dish_reason[:50]}...")
                
                formatted_dishes.append({
                    'dishName': dish_name,
                    'calorie': dish.get('calorie', '未知'),
                    'cookingMethod': dish.get('cookingMethod', '请参考菜谱')[:50],
                    'reason': dish_reason
                })
            
            # 生成整体推荐原因摘要
            print(f"    🔄 生成整体推荐原因...")
            overall_reason = generate_overall_reason(user_profile, goal_info, schedule_info)
            print(f"    💡 整体原因: {overall_reason}")
            print(f"    {'='*50}\n")
            
            return formatted_dishes, overall_reason
        else:
            error_body = response.text[:200]
            print(f"    ❌ API调用失败")
            print(f"    📄 HTTP状态码: {response.status_code}")
            print(f"    📄 错误信息: {error_body}")
            print(f"    🔄 使用备用推荐方案")
            print(f"    {'='*50}\n")
            return get_fallback_diet_recommend()
            
    except json.JSONDecodeError as e:
        print(f"    ❌ JSON解析失败: {str(e)}")
        print(f"    📄 原始内容: {content[:200] if 'content' in locals() else 'N/A'}")
        print(f"    🔄 使用备用推荐方案")
        print(f"    {'='*50}\n")
        return get_fallback_diet_recommend()
    except requests.exceptions.Timeout:
        print(f"    ❌ 请求超时 (20秒)")
        print(f"    🔄 使用备用推荐方案")
        print(f"    {'='*50}\n")
        return get_fallback_diet_recommend()
    except Exception as e:
        print(f"    ❌ 调用失败: {str(e)}")
        print(f"    📄 异常类型: {type(e).__name__}")
        print(f"    🔄 使用备用推荐方案")
        print(f"    {'='*50}\n")
        return get_fallback_diet_recommend()


def generate_overall_reason(user_profile, goal_info, schedule_info):
    """
    生成整体推荐原因（50字以内）
    """
    reasons = []
    
    # 考虑身体情况
    base_info = user_profile.get("基础信息", {})
    core_tags = user_profile.get("核心标签", {})
    
    diseases = [d["标签名"] for d in core_tags.get("疾病标签", [])]
    if diseases:
        reasons.append(f"考虑{'/'.join(diseases)}")
    
    body_tag = core_tags.get("身体状态标签", {})
    if body_tag and body_tag.get('标签名') in ["超重", "肥胖"]:
        reasons.append("控制体重")
    
    # 考虑目标
    if goal_info:
        nutrition_plan = goal_info.get('nutritionPlan', '')
        if nutrition_plan:
            reasons.append(f"目标{nutrition_plan}")
    
    # 考虑日程
    if schedule_info:
        pending = [s for s in schedule_info if not s.get('completed')]
        if pending:
            reasons.append("配合今日日程")
    
    # 考虑饮食偏好
    taste_tags = [t["标签名"] for t in core_tags.get("饮食偏好标签", [])]
    if taste_tags:
        reasons.append(f"符合{'/'.join(taste_tags[:2])}口味")
    
    if reasons:
        return "，".join(reasons) + "，营养均衡易制作"
    else:
        return "根据健康状况推荐，营养均衡易制作"


def get_fallback_diet_recommend():
    """
    AI调用失败时的备用餐饮推荐
    """
    print(f"    📋 使用备用推荐数据库")
    dishes = [
        {
            "dishName": "清蒸鲈鱼",
            "calorie": "105 kcal/100g",
            "cookingMethod": "鱼去鳞内脏，加姜片蒸8分钟，淋酱油葱油",
            "reason": "低脂高蛋白，适合控制体重和心血管健康"
        },
        {
            "dishName": "清炒西兰花",
            "calorie": "34 kcal/100g",
            "cookingMethod": "西兰花焯水，热油快炒1分钟，加盐",
            "reason": "超低热量高纤维，饱腹感强助消化"
        },
        {
            "dishName": "番茄炒蛋",
            "calorie": "90 kcal/100g",
            "cookingMethod": "番茄切块，鸡蛋炒半熟，加番茄翻炒",
            "reason": "营养均衡，蛋白质和维生素丰富"
        },
        {
            "dishName": "糙米饭",
            "calorie": "111 kcal/100g",
            "cookingMethod": "糙米浸泡2小时后煮熟",
            "reason": "慢碳水稳血糖，饱腹感强适合减脂"
        },
        {
            "dishName": "凉拌黄瓜",
            "calorie": "15 kcal/100g",
            "cookingMethod": "黄瓜切片，加蒜末、醋、糖拌匀",
            "reason": "几乎零热量，清爽解腻促进食欲"
        }
    ]
    
    overall_reason = "根据基础健康原则推荐，低脂低卡高营养，易制作"
    print(f"    ✅ 备用推荐: {len(dishes)} 道菜品")
    return dishes, overall_reason
