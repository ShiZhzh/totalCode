import cv2
import os


# 核心：自动创建文件夹（支持嵌套路径，比如Train_png/5/、Train_png/A/）
def create_dir(dir_path):
    if not os.path.exists(dir_path):
        os.makedirs(dir_path)


# 1. 读取标签（用with自动关闭文件，避免资源泄漏）
label_path = "train/label.txt"
with open(label_path, "r", encoding="utf-8") as f:
    label = f.read().split(',')
print(f"标签总数：{len(label)}，即将开始分类保存")

# 2. 配置路径
src_path = 'train/'  # 原始图片路径
save_root = 'Train_png/'  # 分类保存的根文件夹
create_dir(save_root)  # 先创建根文件夹

# 可选：开启A-Z文件夹命名（EMNIST标签1-26对应A-Z，注释掉则用数字标签文件夹）
USE_AZ_FOLDER = True

# 3. 循环分类保存（用label长度循环，不硬编码124800，避免索引越界）
for cnt in range(len(label)):
    # 拼接原始图片路径
    image_path = f"{src_path}{cnt}.png"
    # 读取图片（灰度图读取，EMNIST是单通道，比彩色更省空间，不影响分类）
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

    # 跳过读取失败的图片（避免极少数损坏图片导致程序中断）
    if img is None:
        print(f"警告：图片{image_path}读取失败，跳过")
        continue

    # 获取当前图片的标签，转成字符串（避免类型问题）
    current_label = label[cnt]

    # 若开启A-Z命名，将数字标签1-26转为A-Z
    if USE_AZ_FOLDER:
        # 标签1→A(65)、2→B(66)...26→Z(90)
        folder_name = chr(int(current_label) + 64)
    else:
        folder_name = current_label  # 否则用数字作为文件夹名

    # 拼接最终保存路径（Train_png/A/ 或 Train_png/1/）
    save_dir = f"{save_root}{folder_name}/"
    create_dir(save_dir)  # 自动创建当前标签的子文件夹（只创建1次）
    save_path = f"{save_dir}{cnt}.png"

    # 保存图片
    cv2.imwrite(save_path, img)

    # 打印进度（每1000张打印一次，不刷屏）
    if (cnt + 1) % 1000 == 0:
        print(f"已分类保存 {cnt + 1}/{len(label)} 张图片")

print("✅ 所有图片分类保存完成！")