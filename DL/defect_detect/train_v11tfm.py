#coding:utf-8
import sys
import os
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)
from ultralytics import YOLO
import matplotlib
matplotlib.use('TkAgg')

# 模型配置文件
model_yaml_path = "D:\\IDE\\python_p\\DL\\yolov8\\ultralytics\\cfg\models\\v5\\yolov5s-transformer.yaml"
#数据集配置文件
data_yaml_path = "D:\\IDE\\python_p\\DL\\yolov8\\\datasets\\Data\\data.yaml"
#预训练模型
pre_model_name = 'yolo11s.pt'


if __name__ == '__main__':
    #加载预训练模型
    model = YOLO(model_yaml_path)
    # model = (YOLO(model_yaml_path).load(pre_model_name))
    #训练模型
    results = model.train(data=data_yaml_path,
                          epochs=150,      # 训练轮数
                          batch=16,         # batch大小
                          name='v11NO', # 保存结果的文件夹名称
                          optimizer='SGD',
                          patience=5,
                          val=True) # 优化器