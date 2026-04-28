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
# model_yaml_path = "./ultralytics/cfg/models/tfm/zz.v1.yaml"
# model_yaml_path = "./ultralytics/cfg/models/11/yolo11.yaml"



#数据集配置文件
# data_yaml_path = "./datasets/pcb/data.yaml" #"./datasets/Data/data.yaml"
data_yaml_path = "./datasets/players/data.yaml"
#预训练模型
pre_model_name = './runs/detect/pt/0.5_30.90.pt'

# lr0
if __name__ == '__main__':
    #加载预训练模型
    # model = YOLO("./ultralytics/cfg/models/tfm/zz.nocbam.v1.yaml") # our
    # #训练模型
    # results = model.train(data=data_yaml_path,
    #                       epochs=150,      # 训练轮数
    #                       batch=2,         # batch大小
    #                       name='v11.nocbam.v1', # 保存结果的文件夹名称
    #                       optimizer='SGD',
    #                      lr0=0.01) # 优化器

    model = YOLO("./ultralytics/cfg/models/tfm/zz.v1.yaml") # our
    # model.load(pre_model_name)
    #训练模型
    results = model.train(data=data_yaml_path,
                          # pretrained=pre_model_name,
                          epochs=40,      # 训练轮数
                          # batch=2,         # batch大小
                          batch=4,
                          name='player_0.40', # 保存结果的文件夹名称
                          optimizer='SGD',
                          # lr0=0.01
                          ) # 优化器


    #  #加载预训练模型
    # model = YOLO("./ultralytics/cfg/models/v5/yolov5m.yaml") # our
    # #训练模型
    # results = model.train(data=data_yaml_path,
    #                       epochs=300,      # 训练轮数
    #                       batch=2,         # batch大小
    #                       name='v5m.v1', # 保存结果的文件夹名称
    #                       optimizer='SGD',
    #                      lr0=0.01) # 优化器
    # # 加载预训练模型
    # model = YOLO("./ultralytics/cfg/models/v10/yolov10s.yaml") # our
    # #训练模型
    # results = model.train(data=data_yaml_path,
    #                       epochs=300,      # 训练轮数
    #                       batch=2,         # batch大小
    #                       name='v10s.v1', # 保存结果的文件夹名称
    #                       optimizer='SGD',
    #                      lr0=0.01) # 优化器

    # #加载预训练模型
    # model = YOLO("./ultralytics/cfg/models/11/yolo11m.yaml") # our
    # #训练模型
    # results = model.train(data=data_yaml_path,
    #                       epochs=300,      # 训练轮数
    #                       batch=2,         # batch大小
    #                       name='v11m.v1', # 保存结果的文件夹名称
    #                       optimizer='SGD',
    #                      lr0=0.01) # 优化器
     #加载预训练模型
    # model = YOLO("./ultralytics/cfg/models/11/yolo11s.yaml") # our
    # #训练模型
    # results = model.train(data=data_yaml_path,
    #                       epochs=300,      # 训练轮数
    #                       batch=2,         # batch大小
    #                       name='v11s.v1', # 保存结果的文件夹名称
    #                       optimizer='SGD',
    #                      lr0=0.01) # 优化器