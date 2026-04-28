from ultralytics import YOLO
from ultralytics.utils.torch_utils import get_flops, profile, select_device, time_sync, model_info
import torch


def get_yolo_performance(model_path, imgsz=640, device='auto'):
    """
    获取 YOLO 模型的 FLOPs 和 FPS

    Args:
        model_path: 模型路径或模型名称 (如 'yolov8n.pt')
        imgsz: 输入图像尺寸
        device: 计算设备
    """
    # 加载模型
    model = YOLO(model_path)

    # 选择设备
    device = select_device(device)
    model.model = model.model.to(device)
    model.model.eval()

    print(f"模型: {model_path}")
    print(f"设备: {device}")
    print(f"输入尺寸: {imgsz}")
    print("=" * 50)

    # 1. 获取 FLOPs
    flops = get_flops(model.model, imgsz)
    print(f"FLOPs: {flops:.3f} GFLOPs")

    # 2. 获取模型信息（包含 FLOPs）
    model_info(model.model, verbose=True, imgsz=imgsz)

    # 3. 计算 FPS
    fps_info = calculate_yolo_fps(model.model, imgsz, device)
    print(f"FPS: {fps_info['fps']:.2f}")
    print(f"推理时间: {fps_info['inference_time_ms']:.3f} ms")

    # 4. 详细性能分析
    dummy_input = torch.randn(1, 3, imgsz, imgsz).to(device)
    results = profile(dummy_input, [model.model], n=10, device=device)

    return {
        'flops_gflops': flops,
        'fps': fps_info['fps'],
        'inference_time_ms': fps_info['inference_time_ms'],
        'profile_results': results
    }


def calculate_yolo_fps(model, imgsz=640, device='cpu', num_runs=100, warmup_runs=10):
    """计算 YOLO 模型的 FPS"""
    model.eval()

    # 创建输入张量
    dummy_input = torch.randn(1, 3, imgsz, imgsz).to(device)

    # 预热
    with torch.no_grad():
        for _ in range(warmup_runs):
            _ = model(dummy_input)

    # 同步 CUDA
    if device.type == 'cuda':
        torch.cuda.synchronize()

    # 测量推理时间
    start_time = time_sync()
    with torch.no_grad():
        for _ in range(num_runs):
            _ = model(dummy_input)

    if device.type == 'cuda':
        torch.cuda.synchronize()

    end_time = time_sync()

    total_time = end_time - start_time
    avg_inference_time = total_time / num_runs * 1000  # ms
    fps = 1000 / avg_inference_time

    return {
        'fps': fps,
        'inference_time_ms': avg_inference_time,
        'total_time_s': total_time
    }


# 使用示例
if __name__ == "__main__":
    # 测试不同的 YOLO 模型
    models = ["runs\\detect\\v5C3TR\\weights\\best.pt", "runs\\detect\\train_v11\\weights\\best.pt"]

    for model_name in models:
        try:
            results = get_yolo_performance(model_name, imgsz=640, device='0')
            print(f"\n{model_name} 性能总结:")
            print(f"  FLOPs: {results['flops_gflops']:.3f} GFLOPs")
            print(f"  FPS: {results['fps']:.2f}")
            print(f"  推理时间: {results['inference_time_ms']:.3f} ms")
            print("-" * 50)
        except Exception as e:
            print(f"测试 {model_name} 时出错: {e}")