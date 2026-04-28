import os
import shutil
import win32com.client
import re
from math import ceil, sqrt
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
import numpy as np
from difflib import SequenceMatcher


def get_desktop_folders():
    shell = win32com.client.Dispatch("WScript.Shell")
    desktop_path = shell.SpecialFolders("Desktop")
    folders = [
        f for f in os.listdir(desktop_path)
        if os.path.isdir(os.path.join(desktop_path, f))
           and not f.endswith('.lnk')
           and f.lower() != 'desktop.ini'
           and not f.lower().startswith('cluster_')
    ]
    return desktop_path, sorted(folders)


def preprocess_name(name):
    # 改进预处理逻辑：保留字母、汉字和空格，去除特殊字符和多余空格
    name = re.sub(r'[^a-zA-Z\u4e00-\u9fa5\s]', '', name)  # 保留字母和汉字
    name = re.sub(r'\s+', ' ', name).strip()  # 去除多余空格
    if len(name) <= 1:  # 跳过单个字的文件夹名
        return name  # 保留单字符，但不作为聚类依据
    return name if name else "default"  # 如果结果为空，返回默认值


def cluster_folders_by_name(folder_names, n_clusters=None):
    # 预处理文件夹名
    processed_names = [preprocess_name(name) for name in folder_names]
    # 检查是否仍有有效的文件夹名
    if not any(processed_names):
        print("预处理后的文件夹名均无有效内容，无法进行聚类。")
        return [-1 for _ in folder_names]
    # 使用TF-IDF对文件夹名进行向量化
    vectorizer = TfidfVectorizer(analyzer='char', ngram_range=(2, 4))
    try:
        tfidf_features = vectorizer.fit_transform(processed_names)
    except ValueError as e:
        print(f"TF-IDF 向量化失败: {e}")
        return [-1 for _ in folder_names]
    # 添加名称长度作为特征
    name_lengths = np.array([[len(name)] for name in processed_names])
    # 合并 TF-IDF 特征和名称长度特征
    combined_features = np.hstack((tfidf_features.toarray(), name_lengths))
    # 自动确定聚类数
    if n_clusters is None:
        n_clusters = max(2, min(ceil(sqrt(len(processed_names))), len(processed_names)))
    kmeans = KMeans(n_clusters=n_clusters, random_state=0, n_init='auto')
    labels = kmeans.fit_predict(combined_features)
    # 返回与原文件夹顺序一致的labels（无效的为-1）
    label_map = {name: label for name, label in zip(folder_names, labels)}
    return [label_map.get(name, -1) for name in folder_names]


def extract_prefix(name):
    """提取文件名前缀，忽略数字后缀和扩展名"""
    name = os.path.splitext(name)[0]  # 去除扩展名
    # 移除尾部数字
    name = re.sub(r'[-_]\d+$', '', name)
    # 查找第一个特殊字符或数字的位置
    match = re.search(r'[-_]', name)
    if match:
        return name[:match.start()]
    return name


def is_single_char(name):
    """判断是否为单字符文件夹"""
    name = os.path.basename(name)
    name = os.path.splitext(name)[0]  # 去除扩展名
    return len(name) == 1


def is_number(s):
    """判断字符串是否为数字"""
    return s.isdigit()


def is_letter(s):
    """判断字符串是否为字母"""
    return s.isalpha() and s.lower() in 'abcdefghijklmnopqrstuvwxyz'


def filename_similarity(file1, file2):
    """计算文件名相似度，专注于前缀匹配和单字符分类"""
    name1 = os.path.basename(file1)
    name2 = os.path.basename(file2)

    # 1. 单字符特殊处理
    if is_single_char(name1) and is_single_char(name2):
        # 如果都是数字，归为一类
        if is_number(name1) and is_number(name2):
            return 1.0
        # 如果都是字母，归为一类
        elif is_letter(name1) and is_letter(name2):
            return 1.0
        else:
            return 0.0

    # 2. 提取前缀并比较
    prefix1 = extract_prefix(name1)
    prefix2 = extract_prefix(name2)

    # 如果前缀完全相同，高相似度
    if prefix1 and prefix2 and prefix1 == prefix2:
        return 1.0

    # 3. 中文相似度
    zh1 = ''.join([c for c in name1 if '\u4e00' <= c <= '\u9fa5'])
    zh2 = ''.join([c for c in name2 if '\u4e00' <= c <= '\u9fa5'])
    if zh1 and zh2:
        sim_zh = SequenceMatcher(None, zh1, zh2).ratio()
        if sim_zh > 0.7:
            return 1.0

    # 4. 普通相似度
    sim = SequenceMatcher(None, name1, name2).ratio()
    return sim


def cluster_folders_and_files(items, n_clusters=None):
    """基于相似度的自定义聚类算法"""
    # 预处理：获取文件名
    basenames = [os.path.basename(item) for item in items]

    # 构建相似性矩阵
    n = len(items)
    similarity_matrix = np.zeros((n, n))

    for i in range(n):
        for j in range(i + 1, n):  # 只计算上三角部分
            sim = filename_similarity(basenames[i], basenames[j])
            similarity_matrix[i][j] = similarity_matrix[j][i] = sim

    # 聚类
    labels = [-1] * n
    current_label = 0

    # 先处理单字符项目
    # 找出所有单字符文件或文件夹的索引
    single_char_indices = [i for i, name in enumerate(basenames) if is_single_char(name)]
    # 从单字符项目中进一步筛选出数字的索引
    digit_indices = [i for i in single_char_indices if is_number(os.path.splitext(basenames[i])[0])]
    # 从单字符项目中进一步筛选出字母的索引
    letter_indices = [i for i in single_char_indices if is_letter(os.path.splitext(basenames[i])[0])]

    # 数字聚类
    # 将所有数字单字符项目分配到一个聚类中
    if digit_indices:
        for i in digit_indices:
            labels[i] = current_label  # 为数字单字符项目分配当前聚类标签
        current_label += 1  # 更新聚类标签

    # 字母聚类
    # 将所有字母单字符项目分配到一个聚类中
    if letter_indices:
        for i in letter_indices:
            labels[i] = current_label  # 为字母单字符项目分配当前聚类标签
        current_label += 1  # 更新聚类标签

    # 处理其他项目：基于前缀和相似度
    for i in range(n):
        if labels[i] != -1:
            continue  # 已经分类过的项目跳过

        # 为当前未分类项目分配新的聚类标签
        labels[i] = current_label
        for j in range(n):
            # 如果两个项目未分类且相似度大于0.7，则归为同一聚类
            if i != j and labels[j] == -1 and similarity_matrix[i][j] > 0.7:
                labels[j] = current_label
        current_label += 1  # 更新聚类标签

    return labels  # 返回所有项目的聚类标签


def move_items_by_cluster(move_func=None):
    """根据聚类结果移动文件和文件夹，可选择使用自定义移动函数"""
    # 获取桌面路径
    shell = win32com.client.Dispatch("WScript.Shell")
    desktop_path = shell.SpecialFolders("Desktop")
    # 获取桌面上的所有文件和文件夹（排除快捷方式和 desktop.ini）
    items = [
        os.path.join(desktop_path, f) for f in os.listdir(desktop_path)
        if not f.endswith('.lnk') and f.lower() != 'desktop.ini'  # 跳过快捷方式和 desktop.ini
    ]
    if not items:
        print("桌面上没有可分类的文件或文件夹。")
        return  # 如果桌面没有可分类的项目，直接返回

    # 调用聚类函数对项目进行分类
    labels = cluster_folders_and_files(items)
    cluster_map = {}
    for item, label in zip(items, labels):
        if label == -1:
            print(f"跳过无法聚类的项: {os.path.basename(item)}")
            continue
        cluster_map.setdefault(label, []).append(item)
    if not cluster_map:
        print("没有可聚类的文件或文件夹。")
        return
    print("聚类结果如下：")
    for label, group in cluster_map.items():
        print(f"Cluster_{label + 1}: {[os.path.basename(item) for item in group]}")
    for label, group in cluster_map.items():
        if len(group) == 1:
            print(f"跳过单个项，不移动: {os.path.basename(group[0])}")
            continue
        cluster_folder = os.path.join(desktop_path, f"Cluster_{label + 1}")
        if not os.path.exists(cluster_folder):
            os.makedirs(cluster_folder)
        for item in group:
            src = item
            dst = os.path.join(cluster_folder, os.path.basename(item))
            # 检查是否试图将文件夹移动到自身目录中
            if os.path.abspath(src) == os.path.abspath(cluster_folder):
                print(f"跳过移动，避免将文件夹移动到自身目录: {os.path.basename(item)}")
                continue
            print(f"移动 {os.path.basename(item)} 到 {os.path.basename(cluster_folder)} 文件夹")
            if move_func:
                move_func(src, dst)  # 使用传入的移动函数
            else:
                shutil.move(src, dst)  # 默认使用shutil.move
    print("所有文件和文件夹已按聚类分类完成。")


if __name__ == "__main__":
    move_items_by_cluster()
