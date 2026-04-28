import os
import win32com.client
import judge

def test_clustering():
    shell = win32com.client.Dispatch("WScript.Shell")
    desktop_path = shell.SpecialFolders("Desktop")
    items = [
        os.path.join(desktop_path, f) for f in os.listdir(desktop_path)
        if not f.endswith('.lnk') and f.lower() != 'desktop.ini'  # 跳过快捷方式和 desktop.ini
    ]
    if not items:
        print("桌面上没有可分类的文件或文件夹。")
        return
    labels = judge.cluster_folders_and_files(items)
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
        print(f"Cluster_{label+1}: {[os.path.basename(item) for item in group]}")
    
    # 添加额外调试信息
    print("\n测试单字符相似度:")
    print(f"'1' 和 '2' 相似度: {judge.filename_similarity('1', '2')}")
    print(f"'a' 和 'b' 相似度: {judge.filename_similarity('a', 'b')}")
    print(f"'1' 和 'a' 相似度: {judge.filename_similarity('1', 'a')}")
    
    print("\n测试前缀相似度:")
    print(f"'spring-1.jpg' 和 'spring-2.jpg' 相似度: {judge.filename_similarity('spring-1.jpg', 'spring-2.jpg')}")
    print(f"'szz-实验1' 和 'szz-实验2' 相似度: {judge.filename_similarity('szz-实验1', 'szz-实验2')}")
    print(f"'test1.py' 和 'test2.py' 相似度: {judge.filename_similarity('test1.py', 'test2.py')}")

if __name__ == "__main__":
    test_clustering()
