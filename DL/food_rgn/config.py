"""
应用配置文件
"""

# 服务器配置
HOST = '0.0.0.0'
PORT = 5000

# JWT配置
JWT_SECRET_KEY = 'your-secret-key-change-this-in-production'
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_HOURS = 24

# MySQL数据库配置
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'shizhizhuo5615',
    'database': 'food',
    'charset': 'utf8mb4'
}

# YOLO模型配置
# 主模型: yolo1.pt (高精度)
# 备用模型: yolo2.pt (置信度<0.5时使用)
# 模型文件应放在项目根目录下
YOLO_CONFIDENCE_THRESHOLD = 0.5

# 图片上传配置
MAX_IMAGE_SIZE_MB = 5  # 最大图片大小（MB）
MAX_IMAGE_SIZE_BYTES = MAX_IMAGE_SIZE_MB * 1024 * 1024  # 转换为字节

# 菜品库
DISH_LIBRARY = [
    {"dish_name": "清炒西兰花", "sodium_mg": 300, "calorie_kcal": 150, "gi_value": 25, "cooking_method": "清炒", "spicy_level": "不辣", "taste": "清淡"},
    {"dish_name": "清蒸鲈鱼", "sodium_mg": 250, "calorie_kcal": 180, "gi_value": 30, "cooking_method": "清蒸", "spicy_level": "不辣", "taste": "清淡"},
    {"dish_name": "番茄炒蛋", "sodium_mg": 350, "calorie_kcal": 190, "gi_value": 38, "cooking_method": "炒", "spicy_level": "不辣", "taste": "酸甜"},
    {"dish_name": "微辣青椒炒鸡胸肉", "sodium_mg": 320, "calorie_kcal": 170, "gi_value": 28, "cooking_method": "炒", "spicy_level": "微辣", "taste": "咸"},
    {"dish_name": "重辣麻辣香锅", "sodium_mg": 800, "calorie_kcal": 450, "gi_value": 40, "cooking_method": "炒", "spicy_level": "重辣", "taste": "咸"},
    {"dish_name": "糖醋里脊", "sodium_mg": 400, "calorie_kcal": 280, "gi_value": 50, "cooking_method": "炸", "spicy_level": "不辣", "taste": "酸甜"},
    {"dish_name": "杂粮饭", "sodium_mg": 50, "calorie_kcal": 120, "gi_value": 40, "cooking_method": "蒸", "spicy_level": "不辣", "taste": "清淡"},
    {"dish_name": "凉拌黄瓜", "sodium_mg": 200, "calorie_kcal": 80, "gi_value": 15, "cooking_method": "凉拌", "spicy_level": "微辣", "taste": "清淡"},
    {"dish_name": "红烧排骨", "sodium_mg": 600, "calorie_kcal": 350, "gi_value": 45, "cooking_method": "红烧", "spicy_level": "不辣", "taste": "咸"},
    {"dish_name": "南瓜粥", "sodium_mg": 100, "calorie_kcal": 100, "gi_value": 75, "cooking_method": "煮", "spicy_level": "不辣", "taste": "甜"},
    {"dish_name": "清炖鸡汤", "sodium_mg": 280, "calorie_kcal": 200, "gi_value": 0, "cooking_method": "炖", "spicy_level": "不辣", "taste": "清淡"},
    {"dish_name": "甜糯玉米", "sodium_mg": 10, "calorie_kcal": 110, "gi_value": 55, "cooking_method": "煮", "spicy_level": "不辣", "taste": "甜"}
]

en_to_ch = {
    0: {"en_full": "almond", "cn": "杏仁"},
    1: {"en_full": "apple", "cn": "苹果"},
    2: {"en_full": "apricot", "cn": "杏"},
    3: {"en_full": "artichoke", "cn": "洋蓟"},
    4: {"en_full": "asparagus", "cn": "芦笋"},
    5: {"en_full": "avocado", "cn": "牛油果"},
    6: {"en_full": "banana", "cn": "香蕉"},
    7: {"en_full": "bean curd/tofu", "cn": "豆腐"},
    8: {"en_full": "bell pepper/capsicum", "cn": "彩椒"},
    9: {"en_full": "blackberry", "cn": "黑莓"},
    10: {"en_full": "blueberry", "cn": "蓝莓"},
    11: {"en_full": "broccoli", "cn": "西兰花"},
    12: {"en_full": "brussels sprouts", "cn": "球芽甘蓝"},
    13: {"en_full": "cantaloup/cantaloupe", "cn": "哈密瓜"},
    14: {"en_full": "carrot", "cn": "胡萝卜"},
    15: {"en_full": "cauliflower", "cn": "花椰菜"},
    16: {"en_full": "cayenne/cayenne spice/cayenne pepper/cayenne pepper spice/red pepper/red pepper", "cn": "卡宴辣椒"},
    17: {"en_full": "celery", "cn": "芹菜"},
    18: {"en_full": "cherry", "cn": "樱桃"},
    19: {"en_full": "chickpea/garbanzo", "cn": "鹰嘴豆"},
    20: {"en_full": "chili/chili vegetable/chili pepper/chili pepper vegetable/chilli/chilli vegetable/chilly/chilly", "cn": "辣椒"},
    21: {"en_full": "clementine", "cn": "克莱门氏小柑橘"},
    22: {"en_full": "coconut/cocoanut", "cn": "椰子"},
    23: {"en_full": "edible corn/corn/maize", "cn": "玉米"},
    24: {"en_full": "cucumber/cuke", "cn": "黄瓜"},
    25: {"en_full": "date/date fruit", "cn": "椰枣"},
    26: {"en_full": "eggplant/aubergine", "cn": "茄子"},
    27: {"en_full": "fig/fig fruit", "cn": "无花果"},
    28: {"en_full": "garlic/ail", "cn": "大蒜"},
    29: {"en_full": "ginger/gingerroot", "cn": "生姜"},
    30: {"en_full": "Strawberry", "cn": "草莓（大写）"},
    31: {"en_full": "gourd", "cn": "葫芦"},
    32: {"en_full": "grape", "cn": "葡萄"},
    33: {"en_full": "green bean", "cn": "四季豆"},
    34: {"en_full": "green onion/spring onion/scallion", "cn": "葱"},
    35: {"en_full": "Tomato", "cn": "番茄（大写）"},
    36: {"en_full": "kiwi fruit", "cn": "奇异果"},
    37: {"en_full": "lemon", "cn": "柠檬"},
    38: {"en_full": "lettuce", "cn": "生菜"},
    39: {"en_full": "lime", "cn": "青柠"},
    40: {"en_full": "mandarin orange", "cn": "蜜桔"},
    41: {"en_full": "melon", "cn": "甜瓜"},
    42: {"en_full": "mushroom", "cn": "蘑菇"},
    43: {"en_full": "onion", "cn": "洋葱"},
    44: {"en_full": "orange/orange fruit", "cn": "橙子"},
    45: {"en_full": "papaya", "cn": "木瓜"},
    46: {"en_full": "pea/pea food", "cn": "豌豆"},
    47: {"en_full": "peach", "cn": "桃子"},
    48: {"en_full": "pear", "cn": "梨"},
    49: {"en_full": "persimmon", "cn": "柿子"},
    50: {"en_full": "pickle", "cn": "泡菜"},
    51: {"en_full": "pineapple", "cn": "菠萝"},
    52: {"en_full": "potato", "cn": "土豆"},
    53: {"en_full": "prune", "cn": "西梅"},
    54: {"en_full": "pumpkin", "cn": "南瓜"},
    55: {"en_full": "radish/daikon", "cn": "萝卜"},
    56: {"en_full": "raspberry", "cn": "覆盆子"},
    57: {"en_full": "strawberry", "cn": "草莓"},
    58: {"en_full": "sweet potato", "cn": "红薯"},
    59: {"en_full": "tomato", "cn": "番茄"},
    60: {"en_full": "turnip", "cn": "芜菁"},
    61: {"en_full": "watermelon", "cn": "西瓜"},
    62: {"en_full": "zucchini/courgette", "cn": "西葫芦"}
}

# DeepSeek API 配置
# 模型: deepseek-chat
DEEPSEEK_API_KEY = 'sk-c77d860d24414331974fc8b76492746e'
DEEPSEEK_MODEL = 'deepseek-chat'  # DeepSeek-V3.2
DEEPSEEK_API_URL = 'https://api.deepseek.com/v1/chat/completions'
