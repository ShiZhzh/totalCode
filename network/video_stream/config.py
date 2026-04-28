import json
import os

# 配置文件路径
CONFIG_FILE = os.path.join(os.path.dirname(__file__), 'config.json')

# 默认配置
DEFAULT_CONFIG = {
    "video_disks": [
        {
            "id": "F",
            "name": "F盘视频",
            "path": "F:\\MEDIA"
        },
        {
            "id": "G",
            "name": "G盘视频",
            "path": "G:\\teleplay"
        }
    ],
    "settings": {
        "chunk_size": 524288,  # 2MB chunk size (increased from 1MB)
        "max_chunk_size": 32*1024*1024,  # 
        "default_disk": "default",
        "enable_thumbnails": False,
        "max_folder_depth": 10,
        "max_threads": 3,  # 最大线程数
        "thread_timeout": 300,  # 线程超时时间（秒）
        "read_buffer_size": 134217728  # 128MB 读取缓冲区
    },
    "users": [
        {
            "username": "1",
            "password": "1",
            "role": "admin"
        }
    ]
}


class VideoServerConfig:
    def __init__(self):
        self.config = self.load_config()
        self.disks = {disk['id']: disk for disk in self.config['video_disks']}
        self.chunk_size = self.config['settings']['chunk_size']

    def load_config(self):
        """加载配置文件"""
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                # 验证配置并创建目录
                for disk in config['video_disks']:
                    if not os.path.exists(disk['path']):
                        try:
                            os.makedirs(disk['path'], exist_ok=True)
                            print(f"创建视频目录: {disk['path']}")
                        except Exception as e:
                            print(f"无法创建目录 {disk['path']}: {e}")
                return config
            else:
                # 创建默认配置文件
                self.save_default_config()
                return DEFAULT_CONFIG
        except Exception as e:
            print(f"加载配置文件失败: {e}, 使用默认配置")
            return DEFAULT_CONFIG

    def save_default_config(self):
        """保存默认配置文件"""
        try:
            os.makedirs(DEFAULT_CONFIG['video_disks'][0]['path'], exist_ok=True)
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(DEFAULT_CONFIG, f, ensure_ascii=False, indent=2)
            print(f"已创建默认配置文件: {CONFIG_FILE}")
        except Exception as e:
            print(f"创建配置文件失败: {e}")

    def get_disk_path(self, disk_id):
        """获取硬盘路径"""
        return self.disks.get(disk_id, {}).get('path', '')

    def get_users(self):
        """获取用户列表"""
        return self.config.get('users', [])

    def get_available_disks(self):
        """获取可用的硬盘列表"""
        available_disks = []
        for disk in self.config['video_disks']:
            if os.path.exists(disk['path']):
                available_disks.append(disk)
            else:
                print(f"硬盘路径不存在: {disk['path']}")
        return available_disks


# 全局配置实例
config = VideoServerConfig()
