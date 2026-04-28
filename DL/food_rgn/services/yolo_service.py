"""
YOLO模型服务 - 菜品识别
使用两个YOLO模型，主模型yolo1.pt，备用模型yolo2.pt
"""
import os
import base64
import cv2
import numpy as np
from ultralytics import YOLO
from config import MAX_IMAGE_SIZE_BYTES, en_to_ch

# 模型路径
YOLO1_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'yolo1.pt')
YOLO2_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'yolo2.pt')

# 置信度阈值
CONFIDENCE_THRESHOLD = 0.5

# 默认营养信息（数据库中没有该菜品时使用）
DEFAULT_NUTRITION = {
    'calorie': '150 kcal/100g',
    'allergens': '可能含有常见过敏原，请谨慎食用'
}

# 懒加载模型（避免启动时加载）
_yolo1_model = None
_yolo2_model = None


def load_yolo1():
    """加载YOLO主模型"""
    global _yolo1_model
    if _yolo1_model is None:
        if not os.path.exists(YOLO1_PATH):
            raise FileNotFoundError(f"主模型文件不存在: {YOLO1_PATH}")
        print(f"📦 加载YOLO主模型: {YOLO1_PATH}")
        _yolo1_model = YOLO(YOLO1_PATH)
    return _yolo1_model


def load_yolo2():
    """加载YOLO备用模型"""
    global _yolo2_model
    if _yolo2_model is None:
        if not os.path.exists(YOLO2_PATH):
            raise FileNotFoundError(f"备用模型文件不存在: {YOLO2_PATH}")
        print(f"📦 加载YOLO备用模型: {YOLO2_PATH}")
        _yolo2_model = YOLO(YOLO2_PATH)
    return _yolo2_model


def base64_to_image(base64_str):
    """
    将Base64字符串转换为OpenCV图像
    支持最大5MB的图片
    """
    try:
        # 去除可能的前缀 "data:image/jpeg;base64,"
        if ',' in base64_str:
            base64_str = base64_str.split(',')[1]
        
        # 检查Base64字符串长度（估算解码后的大小）
        # Base64编码后的大小约为原始大小的4/3
        estimated_size = (len(base64_str) * 3) // 4
        max_size_mb = MAX_IMAGE_SIZE_BYTES / (1024 * 1024)
        
        print(f"    📏 估算图片大小: {estimated_size / (1024 * 1024):.2f} MB")
        
        if estimated_size > MAX_IMAGE_SIZE_BYTES:
            error_msg = f"图片过大（约 {estimated_size / (1024 * 1024):.1f} MB），请上传小于 {max_size_mb:.0f} MB的图片"
            print(f"    ❌ {error_msg}")
            raise ValueError(error_msg)
        
        # 解码Base64
        print(f"    🔄 开始Base64解码...")
        img_data = base64.b64decode(base64_str)
        actual_size = len(img_data)
        
        print(f"    ✅ 实际图片大小: {actual_size / (1024 * 1024):.2f} MB ({actual_size} bytes)")
        
        # 再次验证实际大小
        if actual_size > MAX_IMAGE_SIZE_BYTES:
            error_msg = f"图片过大（{actual_size / (1024 * 1024):.1f} MB），请上传小于 {max_size_mb:.0f} MB的图片"
            print(f"    ❌ {error_msg}")
            raise ValueError(error_msg)
        
        # 转换为numpy数组
        print(f"    🔄 解码为图像...")
        nparr = np.frombuffer(img_data, np.uint8)
        
        # 解码为OpenCV图像
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            raise ValueError("图像解码失败，请确保上传的是有效的图片文件（支持JPG、PNG格式）")
        
        # 输出图片尺寸信息
        height, width = img.shape[:2]
        print(f"📐 图片尺寸: {width} x {height} 像素")
        
        # 如果图片过大，自动缩放以优化性能
        max_dimension = 1920  # 最大边长
        if width > max_dimension or height > max_dimension:
            scale = max_dimension / max(width, height)
            new_width = int(width * scale)
            new_height = int(height * scale)
            print(f"    🔄 图片过大，正在缩放...")
            img = cv2.resize(img, (new_width, new_height), interpolation=cv2.INTER_AREA)
            print(f"    ✅ 缩放完成: {new_width} x {new_height} 像素")
        
        return img
    except base64.binascii.Error as e:
        raise ValueError(f"Base64解码失败: {str(e)}")
    except ValueError:
        # 重新抛出 ValueError（包含大小错误）
        raise
    except Exception as e:
        raise ValueError(f"图像解析失败: {str(e)}")


def translate_dish_name(dish_name_en):
    """
    将英文菜品名翻译为中文
    
    Args:
        dish_name_en: 英文菜品名（可能已经是中文）
    
    Returns:
        str: 中文菜品名
    """
    # 如果已经是中文，直接返回
    if any('\u4e00' <= char <= '\u9fff' for char in dish_name_en):
        return dish_name_en
    
    # 转换为小写进行匹配
    dish_name_lower = dish_name_en.lower().strip()
    
    # 遍历翻译表查找匹配
    for key, value in en_to_ch.items():
        en_full = value['en_full'].lower()
        
        # 完全匹配或包含匹配
        if dish_name_lower == en_full or dish_name_lower in en_full.split('/'):
            print(f"    🔄 翻译: {dish_name_en} -> {value['cn']}")
            return value['cn']
        
        # 反向匹配：检查英文名是否包含在en_full中
        for en_variant in en_full.split('/'):
            if dish_name_lower == en_variant.strip():
                print(f"    🔄 翻译: {dish_name_en} -> {value['cn']}")
                return value['cn']
    
    # 未找到翻译，返回原文并记录日志
    print(f"    ⚠️  未找到翻译: {dish_name_en}")
    return dish_name_en


def recognize_dish(base64_image):
    """
    使用YOLO模型识别菜品(支持检测模型和分类模型)
    
    检测模型: 返回类别、置信度、bbox (可能多个)
    分类模型: 返回置信度最高的1个类别
    
    Args:
        base64_image: Base64编码的图片字符串
    
    Returns:
        list: [
            {
                'dish_name': '识别的菜品名称（中文）',
                'confidence': 0.85,
                'bbox': [x1, y1, x2, y2] or None,
                'model_used': 'yolo1' or 'yolo2',
                'model_type': 'detection' or 'classification'
            },
            ...
        ]
        如果未检测到任何菜品,返回空列表 []
    """
    print(f"\n{'='*60}")
    print(f"[YOLO识别] 开始菜品识别")
    
    try:
        # 1. 解析图片
        print(f"  🔍 解析Base64图片...")
        img = base64_to_image(base64_image)
        print(f"  ✅ 图片解析成功: {img.shape}")
        
        # 2. 使用主模型识别
        print(f"  🤖 使用主模型 yolo1.pt 识别...")
        yolo1 = load_yolo1()
        results1 = yolo1.predict(img, conf=CONFIDENCE_THRESHOLD, verbose=False)
        
        # 收集所有检测结果
        all_detections = []
        
        # 判断模型类型(检测 vs 分类)
        if len(results1) > 0:
            result = results1[0]
            
            has_boxes = hasattr(result, 'boxes') and result.boxes is not None and len(result.boxes) > 0
            has_probs = hasattr(result, 'probs') and result.probs is not None
            
            if not has_boxes and has_probs:
                # 分类模型
                print(f"  📊 主模型类型: 分类模型")
                probs = result.probs
                
                top1_idx = probs.top1
                top1_conf = probs.top1conf.cpu().item()
                class_names = result.names
                
                print(f"  📊 主模型分类结果:")
                print(f"     - Top-1 索引: {top1_idx}")
                print(f"     - Top-1 置信度: {top1_conf:.4f}")
                
                if top1_conf >= CONFIDENCE_THRESHOLD:
                    dish_name_raw = class_names[int(top1_idx)] if int(top1_idx) in class_names else f"未知菜品{top1_idx}"
                    dish_name = translate_dish_name(dish_name_raw)  # 翻译为中文
                    confidence_val = float(top1_conf)
                    
                    print(f"     ✅ {dish_name} - 置信度: {confidence_val:.2f}")
                    
                    all_detections.append({
                        'dish_name': dish_name,
                        'confidence': confidence_val,
                        'bbox': None,
                        'model_used': 'yolo1',
                        'model_type': 'classification'
                    })
                else:
                    print(f"     ⚠️  置信度 {top1_conf:.2f} 低于阈值 {CONFIDENCE_THRESHOLD}")
            
            elif has_boxes:
                # 检测模型
                print(f"  📊 主模型类型: 检测模型")
                boxes = result.boxes
                confidences = boxes.conf.cpu().numpy()
                classes = boxes.cls.cpu().numpy()
                xyxy = boxes.xyxy.cpu().numpy()
                class_names = result.names
                
                print(f"  📊 主模型检测到 {len(confidences)} 个目标:")
                
                for i in range(len(confidences)):
                    confidence = float(confidences[i])
                    class_id = int(classes[i])
                    bbox = xyxy[i].tolist()
                    dish_name_raw = class_names[class_id] if class_id in class_names else f"未知菜品{class_id}"
                    dish_name = translate_dish_name(dish_name_raw)  # 翻译为中文
                    
                    print(f"     {i+1}. {dish_name} - 置信度: {confidence:.2f}")
                    
                    all_detections.append({
                        'dish_name': dish_name,
                        'confidence': confidence,
                        'bbox': bbox,
                        'model_used': 'yolo1',
                        'model_type': 'detection'
                    })
            else:
                print(f"  ⚠️  主模型未检测到任何菜品 (has_boxes={has_boxes}, has_probs={has_probs})")
        else:
            print(f"  ⚠️  主模型返回空结果")
        
        # 3. 如果主模型没有检测到任何目标,使用备用模型
        if len(all_detections) == 0:
            print(f"  🔄 主模型无结果,尝试备用模型 yolo2.pt...")
            
            yolo2 = load_yolo2()
            results2 = yolo2.predict(img, conf=CONFIDENCE_THRESHOLD, verbose=False)
            
            if len(results2) > 0:
                result = results2[0]
                
                has_boxes = hasattr(result, 'boxes') and result.boxes is not None and len(result.boxes) > 0
                has_probs = hasattr(result, 'probs') and result.probs is not None
                
                if not has_boxes and has_probs:
                    # 分类模型
                    print(f"  📊 备用模型类型: 分类模型")
                    probs = result.probs
                    
                    top1_idx = probs.top1
                    top1_conf = probs.top1conf.cpu().item()
                    class_names = result.names
                    
                    print(f"  📊 备用模型分类结果:")
                    print(f"     - Top-1 索引: {top1_idx}")
                    print(f"     - Top-1 置信度: {top1_conf:.4f}")
                    
                    if top1_conf >= CONFIDENCE_THRESHOLD:
                        dish_name_raw = class_names[int(top1_idx)] if int(top1_idx) in class_names else f"未知菜品{top1_idx}"
                        dish_name = translate_dish_name(dish_name_raw)  # 翻译为中文
                        confidence_val = float(top1_conf)
                        
                        print(f"     ✅ {dish_name} - 置信度: {confidence_val:.2f}")
                        
                        all_detections.append({
                            'dish_name': dish_name,
                            'confidence': confidence_val,
                            'bbox': None,
                            'model_used': 'yolo2',
                            'model_type': 'classification'
                        })
                    else:
                        print(f"     ⚠️  置信度 {top1_conf:.2f} 低于阈值 {CONFIDENCE_THRESHOLD}")
                
                elif has_boxes:
                    # 检测模型
                    print(f"  📊 备用模型类型: 检测模型")
                    boxes = result.boxes
                    confidences = boxes.conf.cpu().numpy()
                    classes = boxes.cls.cpu().numpy()
                    xyxy = boxes.xyxy.cpu().numpy()
                    class_names = result.names
                    
                    print(f"  📊 备用模型检测到 {len(confidences)} 个目标:")
                    
                    for i in range(len(confidences)):
                        confidence = float(confidences[i])
                        class_id = int(classes[i])
                        bbox = xyxy[i].tolist()
                        dish_name_raw = class_names[class_id] if class_id in class_names else f"未知菜品{class_id}"
                        dish_name = translate_dish_name(dish_name_raw)  # 翻译为中文
                        
                        print(f"     {i+1}. {dish_name} - 置信度: {confidence:.2f}")
                        
                        all_detections.append({
                            'dish_name': dish_name,
                            'confidence': confidence,
                            'bbox': bbox,
                            'model_used': 'yolo2',
                            'model_type': 'detection'
                        })
                else:
                    print(f"  ⚠️  备用模型也未检测到菜品 (has_boxes={has_boxes}, has_probs={has_probs})")
            else:
                print(f"  ⚠️  备用模型返回空结果")
        
        # 4. 返回所有检测结果
        if len(all_detections) == 0:
            print(f"  ❌ 两个模型均未识别到菜品")
            print(f"{'='*60}\n")
            return []
        
        print(f"  ✅ 识别完成,共检测到 {len(all_detections)} 个菜品")
        for i, det in enumerate(all_detections, 1):
            bbox_info = f"bbox: {det['bbox']}" if det['bbox'] else "无bbox(分类模型)"
            print(f"     {i}. {det['dish_name']} (置信度: {det['confidence']:.2f}, 模型: {det['model_used']}, 类型: {det['model_type']}, {bbox_info})")
        print(f"{'='*60}\n")
        
        return all_detections
        
    except Exception as e:
        print(f"  ❌ YOLO识别失败: {str(e)}")
        import traceback
        print(f"  📄 错误堆栈:")
        traceback.print_exc()
        print(f"{'='*60}\n")
        raise e


def get_default_nutrition():
    """
    获取默认营养信息（数据库中没有该菜品时使用）
    """
    return DEFAULT_NUTRITION.copy()
