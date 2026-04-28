#coding:utf-8
import sys
import os
import torch
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)
from ultralytics import YOLO
import matplotlib
matplotlib.use('TkAgg')

# 模型配置文件
model_yaml_path = "./ultralytics/cfg/models/11/yolo11n.yaml"
# model_yaml_path_my = "D:\\IDE\\python_p\\DL\\yolov8\\ultralytics\\cfg\models\\tfm\\my.yaml"
# model_yaml_path_v5_c3tr = "D:\\IDE\\python_p\\DL\\yolov8\\ultralytics\\cfg\\models\\v5\\yolov5s-transformer.yaml"
# model_yaml_path_none = "D:\\IDE\\python_p\\DL\\yolov8\\ultralytics\\cfg\\models\\tfm\\none.yaml"
#数据集配置文件
# data_yaml_path = "D:\\IDE\\python_p\\DL\\yolov8\\\datasets\\Data\\data.yaml"
data_yaml_path = "./datasets/players/data.yaml"
#预训练模型
pre_model_name = 'yolo11n.pt'


if __name__ == '__main__':
    #加载预训练模型
    model = YOLO(model_yaml_path)
    model.load(pre_model_name)
    #训练模型
    results = model.train(data=data_yaml_path,
                          epochs=300,      # 训练轮数
                          batch=16,         # batch大小
                          name='v11n_player_300', # 保存结果的文件夹名称
                          optimizer='SGD') # 优化器
    # del model
    # torch.cuda.empty_cache()
    # model2 =YOLO(model_yaml_path_v5_c3tr)
    # result2 = model2.train(data=data_yaml_path,
    #                       epochs=150,  # 训练轮数
    #                       batch=16,  # batch大小
    #                       name='v5_c3tr',  # 保存结果的文件夹名称
    #                       optimizer='SGD')  # 优化器
    # del model
    # torch.cuda.empty_cache()
    # model3 = YOLO(model_yaml_path_none)
    # result3 = model3.train(data=data_yaml_path,
    #                       epochs=150,  # 训练轮数
    #                       batch=16,  # batch大小
    #                       name='v11NO',  # 保存结果的文件夹名称
    #                       optimizer='SGD')  # 优化器
