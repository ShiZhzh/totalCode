#coding:utf-8
from ultralytics import YOLO
import cv2

# 所有核心逻辑必须放在 if __name__ == '__main__': 内部
if __name__ == '__main__':
    # 所需加载的模型目录
    path = 'models/v5TR.pt'
    # 数据集配置文件路径（指向 data.yaml）
    test_data_config = "D:/IDE/python_p/DL/yolov8/datasets/Data/data.yaml"

    # 加载预训练模型
    model = YOLO(path, task='detect')

    # 在测试数据集上验证模型并计算mAP
    # 可选：添加 workers=0 禁用多进程（若仍报错可尝试）
    results = model.val(
        data=test_data_config,
        split='test',
        workers=0  # 临时禁用多进程（Windows 下部分环境需此设置）
    )

    # 提取mAP指标
    map50 = results.box.map50  # mAP@50
    map50_95 = results.box.map  # mAP@50:95

    print(f"mAP@50: {map50:.4f}")
    print(f"mAP@50:95: {map50_95:.4f}")

    # 查看详细的每类别指标
    print(f"所有类别的mAP@50: {results.box.maps}")

# v11   mAP@50: [    0.98995     0.94484     0.96787     0.92902     0.98023]
# v11LK mAP@50: [     0.9814     0.91608     0.93986     0.89854     0.95572]
# v11NO mAP@50: [    0.97446     0.89841     0.93281     0.89325     0.94413]
# v5TR  mAP@50: [    0.98945     0.94217     0.96314     0.93682     0.97138]