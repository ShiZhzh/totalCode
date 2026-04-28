import win32con
import win32gui

import judge
import run  # 修改：将 test 改为 run
import os
import shutil
import win32com.client

# 全局变量用于记录操作历史
operation_history = []

def move_with_undo(src, dst):
    """移动文件或文件夹并记录操作历史"""
    if not os.path.exists(src):
        print(f"源路径不存在: {src}")
        return
    if os.path.exists(dst):
        print(f"目标路径已存在，跳过移动: {dst}")
        return
    if not os.path.exists(os.path.dirname(dst)):
        os.makedirs(os.path.dirname(dst))
    shutil.move(src, dst)
    operation_history.append((src, dst))
    print(f"移动 {src} 到 {dst}")

def undo_last_operation():
    """撤回所有操作并删除所有新生成的文件夹"""
    if not operation_history:
        print("没有可撤回的操作。")
        return
    print("开始撤回操作...")
    while operation_history:
        src, dst = operation_history.pop()
        if os.path.exists(dst):
            shutil.move(dst, src)
            print(f"撤回操作: 将 {dst} 移回到 {src}")
        else:
            print(f"无法撤回操作，目标路径不存在: {dst}")
    
    # 删除所有新生成的文件夹
    shell = win32com.client.Dispatch("WScript.Shell")
    desktop_path = shell.SpecialFolders("Desktop")
    
    # 定义更全面的文件夹过滤标准
    def is_generated_folder(folder_name):
        # 1. 检查前缀
        if any(folder_name.lower().startswith(prefix) for prefix in ['cluster_', 'keyword_']):
            return True
        # 2. 检查特定文件夹名
        if folder_name.lower() in ["lnk_backup", "no_extension"]:
            return True
        # 3. 检查已知文件扩展名名称的文件夹（按文件类型分类创建的）
        common_extensions = ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'doc', 'docx', 'xls', 'xlsx',
                             'ppt', 'pptx', 'pdf', 'txt', 'zip', 'rar', 'exe', 'mp3', 'mp4', 'avi']
        if folder_name.lower() in common_extensions:
            return True
        
        # 4. 检查是否由 classify_by_name 生成的文件夹
        folder_path = os.path.join(desktop_path, folder_name)
        if os.path.isdir(folder_path):
            try:
                # 检查是否有子文件夹
                subfolders = [f for f in os.listdir(folder_path) if os.path.isdir(os.path.join(folder_path, f))]
                if len(subfolders) >= 2:  # 如果有至少两个子文件夹
                    # 检查是否所有子文件夹都移自桌面（即在operation_history中有记录）
                    for subfolder in subfolders:
                        subfolder_path = os.path.join(folder_path, subfolder)
                        # 如果这个子文件夹的移动操作在历史记录中
                        if any(dst == subfolder_path for _, dst in operation_history):
                            return True
            except:
                pass  # 忽略任何错误
        
        return False
    
    generated_folders = [
        os.path.join(desktop_path, f) for f in os.listdir(desktop_path)
        if os.path.isdir(os.path.join(desktop_path, f)) and is_generated_folder(f)
    ]
    
    for folder in generated_folders:
        try:
            shutil.rmtree(folder)
            print(f"删除新生成的文件夹: {folder}")
        except Exception as e:
            print(f"无法删除文件夹 {folder}: {e}")
    print("所有操作已撤回完成，所有新生成的文件夹已删除。")

def classify_by_name():
    print("按名字标准分类：")
    from run import move_folders_to_common_folder  # 修改：从 run 模块导入
    move_folders_to_common_folder(move_with_undo)  # 传递 move_with_undo 函数

def classify_by_file_type():
    print("按文件类型分类：")
    shell = win32com.client.Dispatch("WScript.Shell")
    desktop_path = shell.SpecialFolders("Desktop")
    files = [
        f for f in os.listdir(desktop_path)
        if os.path.isfile(os.path.join(desktop_path, f)) and not f.endswith('.lnk')  # 跳过 .lnk 文件
    ]
    if not files:
        print("桌面上没有文件可分类。")
        return
    file_type_map = {}
    for file in files:
        ext = os.path.splitext(file)[1].lower() or "no_extension"
        file_type_map.setdefault(ext, []).append(file)
    for ext, group in file_type_map.items():
        folder_name = ext.strip(".") or "No_Extension"
        target_folder = os.path.join(desktop_path, folder_name)
        if not os.path.exists(target_folder):
            os.makedirs(target_folder)
        for file in group:
            src = os.path.join(desktop_path, file)
            dst = os.path.join(target_folder, file)
            move_with_undo(src, dst)
    print("所有文件已按文件类型分类完成。")

def classify_intelligently():
    print("智能分类：")
    print("正在执行针对文件夹的智能分类...")
    judge.move_items_by_cluster(move_with_undo)  # 直接调用函数并传递 move_with_undo
    print("智能分类完成。")

def classify_by_keyword():
    print("按关键词分类：")
    keyword = input("请输入关键词: ").strip()
    if not keyword:
        print("关键词不能为空，请重新输入。")
        return classify_by_keyword()
    run.move_folders_by_keyword(keyword, move_with_undo)  # 修改：使用 run 模块

def backup_lnk_positions():
    print("备份 .lnk 文件的桌面排布：")
    shell = win32com.client.Dispatch("WScript.Shell")
    desktop_path = shell.SpecialFolders("Desktop")
    lnk_files = [
        f for f in os.listdir(desktop_path)
        if f.endswith('.lnk')
    ]
    if not lnk_files:
        print("桌面上没有 .lnk 文件需要备份。")
        return
    backup_folder = os.path.join(desktop_path, "LNK_Backup")
    if not os.path.exists(backup_folder):
        os.makedirs(backup_folder)
    backup_file = os.path.join(backup_folder, "lnk_positions.txt")
    with open(backup_file, "w", encoding="utf-8") as f:
        for lnk in lnk_files:
            lnk_path = os.path.join(desktop_path, lnk)
            hwnd = win32gui.FindWindow(None, lnk)
            if hwnd:
                rect = win32gui.GetWindowRect(hwnd)
                f.write(f"{lnk},{rect[0]},{rect[1]}\n")
                print(f"备份 {lnk} 的位置: ({rect[0]}, {rect[1]})")
            else:
                # 如果窗口句柄无效，记录默认位置 (0, 0)
                f.write(f"{lnk},0,0\n")
                print(f"备份 {lnk} 的位置: (0, 0) - 窗口句柄无效")
            # 复制 .lnk 文件到备份文件夹
            shutil.copy(lnk_path, os.path.join(backup_folder, lnk))
            print(f"复制 {lnk} 到备份文件夹 {backup_folder}")
    print(f".lnk 文件的桌面排布已备份到 {backup_folder}。")

def restore_lnk_positions():
    print("还原 .lnk 文件的桌面排布：")
    shell = win32com.client.Dispatch("WScript.Shell")
    desktop_path = shell.SpecialFolders("Desktop")
    backup_folder = os.path.join(desktop_path, "LNK_Backup")
    backup_file = os.path.join(backup_folder, "lnk_positions.txt")
    if not os.path.exists(backup_file):
        print("未找到备份文件，无法还原。")
        return
    with open(backup_file, "r", encoding="utf-8") as f:
        for line in f:
            lnk, x, y = line.strip().split(",")
            lnk_path = os.path.join(backup_folder, lnk)
            if os.path.exists(lnk_path):
                # 将 .lnk 文件还原到桌面
                restored_path = os.path.join(desktop_path, lnk)
                shutil.move(lnk_path, restored_path)
                hwnd = win32gui.FindWindow(None, lnk)
                if hwnd:
                    win32gui.SetWindowPos(hwnd, win32con.HWND_TOP, int(x), int(y), 0, 0, win32con.SWP_NOSIZE | win32con.SWP_NOZORDER)
                    print(f"还原 {lnk} 到位置: ({x}, {y})")
                else:
                    print(f"跳过还原位置: {lnk} - 窗口句柄无效")
            else:
                print(f"跳过 {lnk}，文件不存在于备份文件夹中。")
    print("所有 .lnk 文件的桌面排布已还原。")

def main():
    while True:
        print("\n请选择分类模式：")
        print("1. 按名字标准分类")
        print("2. 按文件类型分类")
        print("3. 智能分类")
        print("4. 按关键词分类")
        print("5. 备份 .lnk 文件桌面排布")
        print("6. 还原 .lnk 文件桌面排布")
        print("7. 撤回上一次操作")
        print("8. 退出")
        choice = input("请输入选项 (1/2/3/4/5/6/7/8): ").strip()
        if choice == "1":
            classify_by_name()
        elif choice == "2":
            classify_by_file_type()
        elif choice == "3":
            classify_intelligently()
        elif choice == "4":
            classify_by_keyword()
        elif choice == "5":
            backup_lnk_positions()
        elif choice == "6":
            restore_lnk_positions()
        elif choice == "7":
            undo_last_operation()
        elif choice == "8":
            print("退出程序。")
            break
        else:
            print("无效选项，请重新输入。")

if __name__ == "__main__":
    main()
