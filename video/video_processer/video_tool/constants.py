import re


TIME_PATTERN = re.compile(r"^([0-1]?\d|2[0-3]):[0-5]\d:[0-5]\d$")

VIDEO_FILETYPES = [
    ("视频文件", "*.mp4 *.mkv *.avi *.mov *.flv *.wmv"),
    ("所有文件", "*.*"),
]

OUTPUT_FILETYPES = [
    ("MP4 视频", "*.mp4"),
    ("MKV 视频", "*.mkv"),
    ("所有文件", "*.*"),
]
