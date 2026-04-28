import os
import shutil
import win32com.client
import judge

def get_desktop_folders():
    shell = win32com.client.Dispatch("WScript.Shell")
    desktop_path = shell.SpecialFolders("Desktop")
    folders = [
        f for f in os.listdir(desktop_path)
        if os.path.isdir(os.path.join(desktop_path, f))
        and not f.endswith('.lnk')
        and f.lower() != 'desktop.ini'
    ]
    return sorted(folders)

def longest_common_prefix(strs):
    if not strs:
        return "Collected_Folders"
    prefix = strs[0]
    for s in strs[1:]:
        while not s.startswith(prefix):
            prefix = prefix[:-1]
            if not prefix:
                return "Collected_Folders"
    return prefix if prefix else "Collected_Folders"

def move_folders_to_common_folder(move_func):
    # 按名字标准分类
    shell = win32com.client.Dispatch("WScript.Shell")
    desktop_path = shell.SpecialFolders("Desktop")
    folders = get_desktop_folders()
    if not folders:
        print("桌面上没有可移动的文件夹。")
        return
    # 跳过单个字的文件夹
    folders = [folder for folder in folders if len(folder) > 1]
    if not folders:
        print("没有符合条件的文件夹（跳过了单个字的文件夹）。")
        return
    common_prefix = longest_common_prefix(folders)
    target_folder = os.path.join(desktop_path, common_prefix)
    if not os.path.exists(target_folder):
        os.makedirs(target_folder)
    for folder in folders:
        src = os.path.join(desktop_path, folder)
        dst = os.path.join(target_folder, folder)
        # 检查是否试图将文件夹移动到自身目录中
        if os.path.abspath(src) == os.path.abspath(target_folder) or os.path.commonpath([src, dst]) == src:
            print(f"跳过移动，避免将文件夹移动到自身目录: {folder}")
            continue
        move_func(src, dst)  # 使用传入的 move_func
    print("所有文件夹已移动完成。")

def move_folders_by_keyword(keyword, move_func):
    # 按关键词分类
    shell = win32com.client.Dispatch("WScript.Shell")
    desktop_path = shell.SpecialFolders("Desktop")
    folders = get_desktop_folders()
    if not folders:
        print("桌面上没有可移动的文件夹。")
        return
    target_folder = os.path.join(desktop_path, f"Keyword_{keyword}")
    if not os.path.exists(target_folder):
        os.makedirs(target_folder)
    moved = False
    for folder in folders:
        if keyword.lower() in folder.lower():
            src = os.path.join(desktop_path, folder)
            dst = os.path.join(target_folder, folder)
            move_func(src, dst)  # 使用传入的 move_func
            moved = True
    if not moved:
        print(f"没有包含关键词 '{keyword}' 的文件夹。")
    else:
        print(f"所有包含关键词 '{keyword}' 的文件夹已移动完成。")
