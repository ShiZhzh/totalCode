import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .constants import OUTPUT_FILETYPES, TIME_PATTERN, VIDEO_FILETYPES
from .ffmpeg_service import check_ffmpeg_available, clip_video, merge_videos


class VideoProcessorUI:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("视频处理工具（FFmpeg）")
        self.root.geometry("980x680")

        self.log_queue: queue.Queue[str] = queue.Queue()
        self.running = False

        self._build_ui()
        self._poll_log_queue()
        self._check_ffmpeg()

    def _build_ui(self) -> None:
        container = ttk.Frame(self.root, padding=10)
        container.pack(fill=tk.BOTH, expand=True)

        notebook = ttk.Notebook(container)
        notebook.pack(fill=tk.BOTH, expand=True)

        merge_tab = ttk.Frame(notebook, padding=12)
        clip_tab = ttk.Frame(notebook, padding=12)
        notebook.add(merge_tab, text="视频合并")
        notebook.add(clip_tab, text="视频剪辑")

        self._build_merge_tab(merge_tab)
        self._build_clip_tab(clip_tab)

        log_frame = ttk.LabelFrame(container, text="运行日志", padding=8)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        self.log_text = tk.Text(log_frame, height=12, wrap=tk.WORD)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.configure(yscrollcommand=scrollbar.set)

    def _build_merge_tab(self, parent: ttk.Frame) -> None:
        file_frame = ttk.LabelFrame(parent, text="待合并视频（按顺序）", padding=8)
        file_frame.pack(fill=tk.BOTH, expand=True)

        self.merge_listbox = tk.Listbox(file_frame, selectmode=tk.EXTENDED, height=12)
        self.merge_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        btn_frame = ttk.Frame(file_frame)
        btn_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(8, 0))

        ttk.Button(btn_frame, text="添加文件", command=self._add_merge_files).pack(fill=tk.X, pady=2)
        ttk.Button(btn_frame, text="移除选中", command=self._remove_merge_files).pack(fill=tk.X, pady=2)
        ttk.Button(btn_frame, text="上移", command=self._move_merge_up).pack(fill=tk.X, pady=2)
        ttk.Button(btn_frame, text="下移", command=self._move_merge_down).pack(fill=tk.X, pady=2)
        ttk.Button(btn_frame, text="清空", command=self._clear_merge_files).pack(fill=tk.X, pady=2)

        output_frame = ttk.Frame(parent)
        output_frame.pack(fill=tk.X, pady=(10, 0))
        ttk.Label(output_frame, text="输出文件：").pack(side=tk.LEFT)

        self.merge_output_var = tk.StringVar()
        ttk.Entry(output_frame, textvariable=self.merge_output_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        ttk.Button(output_frame, text="浏览", command=self._browse_merge_output).pack(side=tk.LEFT)

        self.merge_run_button = ttk.Button(parent, text="开始合并", command=self._start_merge)
        self.merge_run_button.pack(anchor=tk.E, pady=(10, 0))

    def _build_clip_tab(self, parent: ttk.Frame) -> None:
        input_frame = ttk.Frame(parent)
        input_frame.pack(fill=tk.X)
        ttk.Label(input_frame, text="输入视频：").pack(side=tk.LEFT)

        self.clip_input_var = tk.StringVar()
        ttk.Entry(input_frame, textvariable=self.clip_input_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        ttk.Button(input_frame, text="浏览", command=self._browse_clip_input).pack(side=tk.LEFT)

        time_frame = ttk.Frame(parent)
        time_frame.pack(fill=tk.X, pady=(10, 0))
        ttk.Label(time_frame, text="开始时间(HH:MM:SS)：").pack(side=tk.LEFT)

        self.clip_start_var = tk.StringVar(value="00:00:00")
        ttk.Entry(time_frame, width=12, textvariable=self.clip_start_var).pack(side=tk.LEFT, padx=(6, 12))

        ttk.Label(time_frame, text="结束时间(HH:MM:SS)：").pack(side=tk.LEFT)
        self.clip_end_var = tk.StringVar(value="00:00:10")
        ttk.Entry(time_frame, width=12, textvariable=self.clip_end_var).pack(side=tk.LEFT, padx=(6, 0))

        option_frame = ttk.Frame(parent)
        option_frame.pack(fill=tk.X, pady=(10, 0))
        self.reencode_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            option_frame,
            text="重新编码（更稳定，速度较慢）",
            variable=self.reencode_var,
        ).pack(side=tk.LEFT)

        output_frame = ttk.Frame(parent)
        output_frame.pack(fill=tk.X, pady=(10, 0))
        ttk.Label(output_frame, text="输出文件：").pack(side=tk.LEFT)

        self.clip_output_var = tk.StringVar()
        ttk.Entry(output_frame, textvariable=self.clip_output_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        ttk.Button(output_frame, text="浏览", command=self._browse_clip_output).pack(side=tk.LEFT)

        self.clip_run_button = ttk.Button(parent, text="开始剪辑", command=self._start_clip)
        self.clip_run_button.pack(anchor=tk.E, pady=(10, 0))

    def _check_ffmpeg(self) -> None:
        if check_ffmpeg_available():
            self._append_log("[系统] 检测到 ffmpeg/ffprobe 环境。")
        else:
            messagebox.showwarning("警告", "未检测到 ffmpeg 或 ffprobe，请确认已安装并加入 PATH。")
            self._append_log("[系统] 未检测到 ffmpeg/ffprobe，请检查环境变量 PATH。")

    def _start_merge(self) -> None:
        if self.running:
            messagebox.showinfo("提示", "当前已有任务在运行，请稍后。")
            return

        files = list(self.merge_listbox.get(0, tk.END))
        output = self.merge_output_var.get().strip()

        if len(files) < 2:
            messagebox.showerror("错误", "至少添加 2 个视频用于合并。")
            return
        if not output:
            messagebox.showerror("错误", "请选择合并输出文件。")
            return

        self._set_running(True)
        threading.Thread(target=self._run_merge_task, args=(files, output), daemon=True).start()

    def _start_clip(self) -> None:
        if self.running:
            messagebox.showinfo("提示", "当前已有任务在运行，请稍后。")
            return

        input_file = self.clip_input_var.get().strip()
        start_time = self.clip_start_var.get().strip()
        end_time = self.clip_end_var.get().strip()
        output_file = self.clip_output_var.get().strip()

        if not input_file or not os.path.exists(input_file):
            messagebox.showerror("错误", "请选择有效的输入视频文件。")
            return
        if not TIME_PATTERN.match(start_time) or not TIME_PATTERN.match(end_time):
            messagebox.showerror("错误", "时间格式必须为 HH:MM:SS。")
            return
        if start_time >= end_time:
            messagebox.showerror("错误", "结束时间必须大于开始时间。")
            return
        if not output_file:
            messagebox.showerror("错误", "请选择剪辑输出文件。")
            return

        self._set_running(True)
        threading.Thread(
            target=self._run_clip_task,
            args=(input_file, start_time, end_time, output_file, self.reencode_var.get()),
            daemon=True,
        ).start()

    def _run_merge_task(self, files: list[str], output: str) -> None:
        try:
            success = merge_videos(files, output, self._append_log)
            if success:
                messagebox.showinfo("完成", "视频合并完成。")
            else:
                messagebox.showerror("失败", "视频合并失败，请查看日志。")
        finally:
            self._set_running(False)

    def _run_clip_task(
        self,
        input_file: str,
        start_time: str,
        end_time: str,
        output_file: str,
        reencode: bool,
    ) -> None:
        try:
            success = clip_video(input_file, start_time, end_time, output_file, reencode, self._append_log)
            if success:
                messagebox.showinfo("完成", "视频剪辑完成。")
            else:
                messagebox.showerror("失败", "视频剪辑失败，请查看日志。")
        finally:
            self._set_running(False)

    def _set_running(self, running: bool) -> None:
        self.running = running
        state = tk.DISABLED if running else tk.NORMAL
        self.merge_run_button.configure(state=state)
        self.clip_run_button.configure(state=state)

    def _append_log(self, message: str) -> None:
        self.log_queue.put(message)

    def _poll_log_queue(self) -> None:
        while not self.log_queue.empty():
            message = self.log_queue.get_nowait()
            self.log_text.insert(tk.END, message + "\n")
            self.log_text.see(tk.END)
        self.root.after(100, self._poll_log_queue)

    def _add_merge_files(self) -> None:
        file_paths = filedialog.askopenfilenames(
            title="选择待合并视频",
            filetypes=VIDEO_FILETYPES,
        )
        for path in file_paths:
            self.merge_listbox.insert(tk.END, path)

    def _remove_merge_files(self) -> None:
        selected = list(self.merge_listbox.curselection())
        selected.reverse()
        for index in selected:
            self.merge_listbox.delete(index)

    def _move_merge_up(self) -> None:
        selected = list(self.merge_listbox.curselection())
        if not selected or selected[0] == 0:
            return
        for index in selected:
            value = self.merge_listbox.get(index)
            self.merge_listbox.delete(index)
            self.merge_listbox.insert(index - 1, value)
        for index in selected:
            self.merge_listbox.select_set(index - 1)

    def _move_merge_down(self) -> None:
        selected = list(self.merge_listbox.curselection())
        if not selected:
            return
        total = self.merge_listbox.size()
        if selected[-1] >= total - 1:
            return
        for index in reversed(selected):
            value = self.merge_listbox.get(index)
            self.merge_listbox.delete(index)
            self.merge_listbox.insert(index + 1, value)
        for index in selected:
            self.merge_listbox.select_set(index + 1)

    def _clear_merge_files(self) -> None:
        self.merge_listbox.delete(0, tk.END)

    def _browse_merge_output(self) -> None:
        path = filedialog.asksaveasfilename(
            title="选择合并输出文件",
            defaultextension=".mp4",
            filetypes=OUTPUT_FILETYPES,
        )
        if path:
            self.merge_output_var.set(path)

    def _browse_clip_input(self) -> None:
        path = filedialog.askopenfilename(
            title="选择输入视频",
            filetypes=VIDEO_FILETYPES,
        )
        if path:
            self.clip_input_var.set(path)

    def _browse_clip_output(self) -> None:
        path = filedialog.asksaveasfilename(
            title="选择剪辑输出文件",
            defaultextension=".mp4",
            filetypes=OUTPUT_FILETYPES,
        )
        if path:
            self.clip_output_var.set(path)
