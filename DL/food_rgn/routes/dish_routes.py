"""
菜品识别和查询路由
"""
import random
from flask import Blueprint, request, jsonify
from database.dish_dao import get_dish_info_from_db, get_all_dish_names
from services.yolo_service import recognize_dish, get_default_nutrition
from config import MAX_IMAGE_SIZE_MB

dish_bp = Blueprint('dish', __name__, url_prefix='/api')


@dish_bp.route('/recognizeDish', methods=['POST'])
def recognize_dish_route():
    """识别菜品图片(DishRecognitionActivity使用) - 使用YOLO模型，支持多个菜品"""
    try:
        dish_image = request.form.get('dishImage', '')
        if not dish_image:
            return jsonify({'success': False, 'error': '未接收到图片数据'}), 400

        print(f"\n[API] 收到菜品识别请求")
        print(f"  📷 Base64字符串长度: {len(dish_image)} 字符")
        
        # 提前检查大小（Base64转字节约为 3/4）
        estimated_bytes = (len(dish_image) * 3) // 4
        estimated_mb = estimated_bytes / (1024 * 1024)
        print(f"  📊 预估原始图片大小: {estimated_mb:.2f} MB")
        print(f"  ⚙️  最大支持图片大小: {MAX_IMAGE_SIZE_MB} MB")
        
        # 提前拒绝过大的请求
        if estimated_bytes > (MAX_IMAGE_SIZE_MB * 1024 * 1024):
            print(f"  ❌ 图片过大: {estimated_mb:.2f} MB > {MAX_IMAGE_SIZE_MB} MB")
            return jsonify({
                'success': False,
                'error': f'图片过大（约{estimated_mb:.1f}MB），请上传小于{MAX_IMAGE_SIZE_MB}MB的图片'
            }), 413
        
        # 使用YOLO模型识别（支持多个菜品）
        detections = recognize_dish(dish_image)
        
        if not detections or len(detections) == 0:
            return jsonify({
                'success': False,
                'error': '未能识别出菜品，请重新拍照或选择更清晰的图片'
            }), 400
        
        print(f"  ✅ YOLO识别成功: 检测到 {len(detections)} 个菜品")
        
        # 为每个检测到的菜品查询数据库信息
        dishes_info = []
        for i, detection in enumerate(detections, 1):
            dish_name = detection['dish_name']
            confidence = detection['confidence']
            bbox = detection.get('bbox')  # 可能为None(分类模型)
            model_used = detection['model_used']
            model_type = detection.get('model_type', 'detection')
            
            print(f"  🔍 处理第 {i} 个菜品: {dish_name} (置信度: {confidence:.2f}, 模型类型: {model_type})")
            
            # 从数据库查询菜品信息（模糊匹配）
            dish_info = get_dish_info_from_db(dish_name)
            
            dish_data = {
                'confidence': round(confidence, 2),
                'modelUsed': model_used,
                'modelType': model_type
            }
            
            # bbox可能为None(分类模型)
            if bbox is not None:
                dish_data['bbox'] = bbox
            else:
                dish_data['bbox'] = None
                print(f"     ℹ️  分类模型,无边界框")
            
            if dish_info:
                print(f"     ✅ 数据库匹配成功: {dish_info['dish_name']}")
                dish_data.update({
                    'dishName': dish_info['dish_name'],
                    'calorie': dish_info['calorie'],
                    'allergens': dish_info['allergens'],
                    'fromDatabase': True
                })
            else:
                # 数据库中没有该菜品，使用默认信息
                print(f"     ⚠️  数据库无匹配，使用默认信息")
                default_nutrition = get_default_nutrition()
                dish_data.update({
                    'dishName': dish_name,
                    'calorie': default_nutrition['calorie'],
                    'allergens': default_nutrition['allergens'],
                    'fromDatabase': False
                })
            
            dishes_info.append(dish_data)
        
        print(f"  ✅ 所有菜品处理完成，返回 {len(dishes_info)} 个结果")
        
        return jsonify({
            'success': True,
            'dishCount': len(dishes_info),
            'dishes': dishes_info
        })

    except ValueError as e:
        # 捕获图片大小或格式错误
        error_msg = str(e)
        print(f"  ❌ 参数错误: {error_msg}")
        
        # 判断是否是大小错误
        if '过大' in error_msg or 'MB' in error_msg:
            return jsonify({
                'success': False,
                'error': error_msg
            }), 413
        else:
            return jsonify({
                'success': False,
                'error': error_msg
            }), 400
    except Exception as e:
        error_msg = str(e)
        print(f"  ❌ 识别失败: {error_msg}")
        
        # 特殊处理 413 错误
        if '413' in error_msg or 'Too Large' in error_msg or 'capacity limit' in error_msg:
            print(f"  ⚠️  检测到大小限制错误")
            return jsonify({
                'success': False,
                'error': f'图片文件过大，请压缩后上传（建议小于{MAX_IMAGE_SIZE_MB}MB）'
            }), 413
        
        return jsonify({'success': False, 'error': f'识别失败: {error_msg}'}), 500


@dish_bp.route('/getDishInfo', methods=['GET'])
def get_dish_info():
    """查询菜品信息(MenuRecognitionActivity使用)"""
    try:
        dish_name = request.args.get('dishName', '').strip()
        if not dish_name:
            return jsonify({'success': False, 'error': '未提供菜品名称'}), 400

        # 从数据库查询菜品信息
        dish_info = get_dish_info_from_db(dish_name)

        if not dish_info:
            return jsonify({
                'success': False,
                'error': f'未找到菜品「{dish_name}」的信息'
            }), 404

        return jsonify({
            'success': True,
            'dishName': dish_info['dish_name'],
            'calorie': dish_info['calorie'],
            'allergens': dish_info['allergens']
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@dish_bp.route('/getRecommendDishes', methods=['GET'])
def get_recommend_dishes():
    """获取推荐菜品(FoodRecommendActivity使用)"""
    try:
        recommend_type = request.args.get('type', '').strip()
        if not recommend_type:
            return jsonify({'success': False, 'error': '未提供推荐类型'}), 400

        # 从数据库随机推荐菜品
        all_dishes = get_all_dish_names()
        num_dishes = min(random.randint(3, 6), len(all_dishes))
        recommended = random.sample(all_dishes, num_dishes)

        return jsonify({
            'success': True,
            'type': recommend_type,
            'dishes': recommended
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@dish_bp.route('/getRelatedDishes', methods=['GET'])
def get_related_dishes():
    """获取相关菜品(FoodRecommendActivity使用)"""
    try:
        dish_name = request.args.get('dishName', '').strip()
        if not dish_name:
            return jsonify({'success': False, 'error': '未提供菜品名称'}), 400

        # 从数据库随机推荐相关菜品
        all_dishes = get_all_dish_names()
        num_related = min(random.randint(3, 5), len(all_dishes))
        related = random.sample(all_dishes, num_related)

        return jsonify({
            'success': True,
            'dishName': dish_name,
            'relatedDishes': related
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
