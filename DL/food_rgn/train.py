#coding:utf-8
import os
import sys

project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)
from ultralytics import YOLO
import matplotlib
matplotlib.use('TkAgg')

# 模型配置文件
model_yaml_path = "./ultralytics/cfg/models/26/yolo26n.yaml"
data_yaml_path = "./datasets/LVIS_Fruits_And_Vegetables/data.yaml"
#预训练模型
pre_model_name = 'yolo26n.pt'


if __name__ == '__main__':
    #加载预训练模型
    model = YOLO(model_yaml_path)
    model.load(pre_model_name)
    #训练模型
    results = model.train(data=data_yaml_path,
                          epochs=150,      # 训练轮数
                          batch=4,         # batch大小
                          name='v26n_fruit_150', # 保存结果的文件夹名称
                          optimizer='SGD') # 优化器
