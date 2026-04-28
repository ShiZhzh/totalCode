"""
菜品推荐服务
"""
from config import DISH_LIBRARY


def calculate_dish_match_score(user_profile, dish):
    """计算菜品匹配度"""
    match_scores = []
    weights = []
    core_tags = user_profile.get("核心标签", {})
    
    # 疾病标签（一票否决）
    for d_tag in core_tags.get("疾病标签", []):
        tag_name = d_tag["标签名"]
        weight = d_tag["权重"]
        if tag_name == "高血压":
            score = 100 if dish["sodium_mg"] <= 500 else 0
        elif tag_name == "糖尿病":
            score = 100 if dish["gi_value"] <= 55 else 0
        else:
            score = 100
        if score == 0:
            return 0.0
        match_scores.append(score)
        weights.append(weight)
    
    # 身体状态标签
    body_tag = core_tags.get("身体状态标签", {})
    body_tag_name = body_tag.get("标签名", "正常")
    body_weight = body_tag.get("权重", 0)
    if body_tag_name in ["超重", "肥胖"]:
        body_score = 100 if dish["calorie_kcal"] <= 200 else 0
    else:
        body_score = 100 if dish["calorie_kcal"] <= 300 else 0
    match_scores.append(body_score)
    weights.append(body_weight)
    
    # 饮食偏好标签
    for t_tag in core_tags.get("饮食偏好标签", []):
        t_tag_name = t_tag["标签名"]
        t_weight = t_tag["权重"]
        if t_tag_name == "清淡":
            taste_score = 100 if dish["taste"] == "清淡" and dish["cooking_method"] in ["蒸", "煮", "清炒", "凉拌"] else 50
        elif t_tag_name == "微辣":
            taste_score = 100 if dish["spicy_level"] == "微辣" else 0
        elif t_tag_name == "重辣":
            taste_score = 100 if dish["spicy_level"] == "重辣" else 0
        elif t_tag_name == "甜":
            taste_score = 100 if dish["taste"] in ["甜", "酸甜"] else 0
        elif t_tag_name == "咸":
            taste_score = 100 if dish["taste"] == "咸" else 0
        elif t_tag_name == "酸甜":
            taste_score = 100 if dish["taste"] == "酸甜" else 0
        else:
            taste_score = 100
        match_scores.append(taste_score)
        weights.append(t_weight)
    
    if sum(weights) == 0:
        return 0.0
    return round(sum([s * w for s, w in zip(match_scores, weights)]) / sum(weights), 1)


def get_dish_recommendations(user_profile, top_n=5):
    """获取菜品推荐列表"""
    dish_scores = []
    for dish in DISH_LIBRARY:
        score = calculate_dish_match_score(user_profile, dish)
        if score > 0:
            dish_scores.append({
                'dishName': dish['dish_name'],
                'matchScore': score,
                'calorie': f"{dish['calorie_kcal']} kcal",
                'sodium': f"{dish['sodium_mg']} mg",
                'giValue': dish['gi_value'],
                'taste': dish['taste'],
                'spicyLevel': dish['spicy_level'],
                'reason': f"钠含量{dish['sodium_mg']}mg，热量{dish['calorie_kcal']}kcal，{dish['taste']}口味，{dish['spicy_level']}"
            })
    
    # 按匹配度排序
    dish_scores.sort(key=lambda x: x['matchScore'], reverse=True)
    return dish_scores[:top_n]
