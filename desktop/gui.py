import tkinter as tk
from tkinter import messagebox, ttk
import main

def classify_by_name():
    main.classify_by_name()
    messagebox.showinfo("完成", "按名字标准分类完成！")

def classify_by_file_type():
    main.classify_by_file_type()
    messagebox.showinfo("完成", "按文件类型分类完成！")

def classify_intelligently():
    status_label.config(text="运行中，请稍候...")
    root.update_idletasks()
    main.judge.move_items_by_cluster(main.move_with_undo)
    status_label.config(text="就绪")
    messagebox.showinfo("完成", "智能分类完成！")

def classify_by_keyword():
    keyword = keyword_entry.get().strip()
    if not keyword:
        messagebox.showerror("错误", "关键词不能为空！")
    else:
        main.run.move_folders_by_keyword(keyword, main.move_with_undo)  # 修改：使用 main.run 而不是 main.test
        messagebox.showinfo("完成", f"按关键词 '{keyword}' 分类完成！")

def backup_lnk_positions():
    status_label.config(text="运行中，请稍候...")
    root.update_idletasks()
    main.backup_lnk_positions()
    status_label.config(text="就绪")
    messagebox.showinfo("完成", ".lnk 文件的桌面排布已备份！")

def restore_lnk_positions():
    status_label.config(text="运行中，请稍候...")
    root.update_idletasks()
    main.restore_lnk_positions()
    status_label.config(text="就绪")
    messagebox.showinfo("完成", ".lnk 文件的桌面排布已还原！")

def undo_last_operation():
    status_label.config(text="运行中，请稍候...")
    root.update_idletasks()
    main.undo_last_operation()
    status_label.config(text="就绪")
    messagebox.showinfo("完成", "撤回上一次操作完成！")

# 创建主窗口
root = tk.Tk()
root.title("桌面分类工具")
root.geometry("520x540")
root.resizable(False, False)

# 设置背景颜色
root.configure(bg="#f0f8ff")

# 标题
tk.Label(root, text="桌面分类工具", font=("宋体", 20, "bold"), fg="blue", bg="#f0f8ff").pack(pady=20)

# 功能按钮区域
button_frame = ttk.Frame(root)
button_frame.pack(pady=10, padx=20, fill="x")

# 美化按钮样式
style = ttk.Style()
style.configure("TButton", font=("宋体", 12), padding=6, background="#add8e6", foreground="black")
style.map("TButton", background=[("active", "#87ceeb")])

# 功能按钮
ttk.Button(button_frame, text="按名字标准分类", command=classify_by_name).pack(pady=5, ipadx=20, fill="x")
ttk.Button(button_frame, text="按文件类型分类", command=classify_by_file_type).pack(pady=5, ipadx=20, fill="x")
ttk.Button(button_frame, text="智能分类", command=classify_intelligently).pack(pady=5, ipadx=20, fill="x")
ttk.Button(button_frame, text="备份 .lnk 文件桌面排布", command=backup_lnk_positions).pack(pady=5, ipadx=10, fill="x")
ttk.Button(button_frame, text="还原 .lnk 文件桌面排布", command=restore_lnk_positions).pack(pady=5, ipadx=10, fill="x")
ttk.Button(button_frame, text="撤回上一次操作", command=undo_last_operation).pack(pady=5, ipadx=20, fill="x")

# 按关键词分类区域
keyword_frame = ttk.Frame(root)
keyword_frame.pack(pady=10, padx=20, fill="x")
tk.Label(keyword_frame, text="请输入关键词：", font=("宋体", 12), bg="#f0f8ff").pack(side="left", padx=5)
keyword_entry = tk.Entry(keyword_frame, font=("宋体", 10))
keyword_entry.pack(side="left", padx=5)
ttk.Button(keyword_frame, text="按关键词分类", command=classify_by_keyword).pack(side="left", padx=5)

# 状态栏
status_label = tk.Label(root, text="就绪", font=("宋体", 10), anchor="w", relief="sunken", bg="#e6f0fa")
status_label.pack(side="bottom", fill="x")

root.mainloop()

## pyinstaller -F -w -i i.ico gui.py
