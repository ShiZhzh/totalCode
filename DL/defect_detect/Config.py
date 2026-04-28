#coding:utf-8

# 图片及视频检测结果保存路径
save_path = 'save_data'

# 使用的模型路径
model_path = 'models/player_yolo11n.150.pt'

# 数据集类别与名称
names = {#0: 'aluminum_wire_bonding_broken',1: 'chip_injury',2: 'chip_scratch',3: 'glue_surface_wrinkle',4: 'gold_wire_bonding_broken'
         # 0:'Missing_hole',1:'Mouse_bite', 2:'Open_circuit', 3:'Short', 4:'Spur',5:'Spurious_copper'
         0:'Ball', 1:'Player', 2:'Referee'}
# 数据集类别中文
# CH_names = ['铝线键合断裂','芯片损伤','芯片划痕','胶面褶皱','金线键合断裂']
CH_names = [#'aluminum_wire_bonding_broken','chip_injury','chip_scratch','glue_surface_wrinkle','gold_wire_bonding_broken'
            # 'Missing_hole', 'Mouse_bite', 'Open_circuit', 'Short', 'Spur','Spurious_copper'
            'Ball', 'Player', 'Referee']
# csv文件保存路径
csv_save_path = 'save_data/save_detect_data.csv'