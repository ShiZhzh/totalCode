import json
import mimetypes
import os
import socket
import urllib.parse
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn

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
        "max_chunk_size": 32 * 1024 * 1024,  #
        "default_disk": "default",
        "enable_thumbnails": False,
        "max_folder_depth": 10,
        "max_threads": 3,  # 最大线程数
        "thread_timeout": 300,  # 线程超时时间（秒）
        "read_buffer_size": 134217728  # 128MB 读取缓冲区
    }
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

# 添加缺失的变量定义
CHUNK_SIZE = config.chunk_size


class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    timeout = 60
    # 增加线程池配置
    max_children = 3  # 最大子线程数
    block_on_close = False  # 关闭时不阻塞

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 线程池管理
        self._thread_count = 0
        self._thread_lock = threading.Lock()
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 33554432)  # 16MB
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 33554432)  # 16MB

    def process_request_thread(self, request, client_address):
        """重写线程处理方法以支持更好的并发控制"""
        with self._thread_lock:
            self._thread_count += 1
        try:
            super().process_request_thread(request, client_address)
        finally:
            with self._thread_lock:
                self._thread_count -= 1


class HighPerformanceVideoHandler(BaseHTTPRequestHandler):
    timeout = 300  # 增加超时时间到5分钟

    def log_message(self, format, *args):
        message = format % args
        # if "/video/" in message or "/api/" in message:
        #     print(f"[{self.address_string()}] {message}")

    def get_folder_content(self, disk_id, folder_path=""):
        """获取指定硬盘和文件夹的内容"""
        disk_path = config.get_disk_path(disk_id)
        if not disk_path or not os.path.exists(disk_path):
            return {"folders": [], "videos": [], "images": []}

        full_path = os.path.join(disk_path, folder_path) if folder_path else disk_path

        if not os.path.exists(full_path):
            return {"folders": [], "videos": [], "images": []}

        video_extensions = ['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v']
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.svg']
        folders = []
        videos = []
        images = []

        try:
            for item in os.listdir(full_path):
                item_path = os.path.join(full_path, item)
                relative_path = os.path.join(folder_path, item).replace('\\', '/') if folder_path else item

                if os.path.isdir(item_path):
                    # 统计文件夹中的视频和图片数量
                    video_count, image_count = self.count_media_in_folder(item_path)
                    folders.append({
                        "name": item,
                        "path": relative_path,
                        "video_count": video_count,
                        "image_count": image_count
                    })
                elif os.path.isfile(item_path) and os.path.getsize(item_path) > 0:
                    if any(item.lower().endswith(ext) for ext in video_extensions):
                        videos.append({
                            "name": item,
                            "path": relative_path
                        })
                    elif any(item.lower().endswith(ext) for ext in image_extensions):
                        images.append({
                            "name": item,
                            "path": relative_path
                        })
        except Exception as e:
            print(f"Error scanning folder {full_path}: {e}")

        # 按名称排序
        folders.sort(key=lambda x: x['name'].lower())
        videos.sort(key=lambda x: x['name'].lower())
        images.sort(key=lambda x: x['name'].lower())

        return {"folders": folders, "videos": videos, "images": images}

    def count_media_in_folder(self, folder_path):
        """递归统计文件夹中的视频和图片文件数量"""
        video_count = 0
        image_count = 0
        video_extensions = ['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v']
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.svg']

        try:
            for root, dirs, files in os.walk(folder_path):
                for file in files:
                    if os.path.getsize(os.path.join(root, file)) > 0:
                        if any(file.lower().endswith(ext) for ext in video_extensions):
                            video_count += 1
                        elif any(file.lower().endswith(ext) for ext in image_extensions):
                            image_count += 1
        except Exception:
            pass

        return video_count, image_count

    def count_videos_in_folder(self, folder_path):
        """递归统计文件夹中的视频文件数量"""
        video_count, _ = self.count_media_in_folder(folder_path)
        return video_count

    def get_first_video(self):
        """获取第一个视频文件"""

        def find_first_video(disk_path, relative=""):
            try:
                items = sorted(os.listdir(disk_path))
                video_extensions = ['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v']

                # 先查找视频文件
                for item in items:
                    item_path = os.path.join(disk_path, item)
                    if os.path.isfile(item_path) and any(item.lower().endswith(ext) for ext in video_extensions):
                        if os.path.getsize(item_path) > 0:
                            relative_path = os.path.join(relative, item).replace('\\', '/') if relative else item
                            return {"name": item, "path": relative_path}

                # 再递归查找文件夹
                for item in items:
                    item_path = os.path.join(disk_path, item)
                    if os.path.isdir(item_path):
                        relative_path = os.path.join(relative, item) if relative else item
                        result = find_first_video(item_path, relative_path)
                        if result:
                            return result
            except Exception:
                pass
            return None

        # 在所有可用硬盘中查找第一个视频
        available_disks = config.get_available_disks()
        for disk in available_disks:
            result = find_first_video(disk['path'])
            if result:
                return {"name": result['name'], "path": f"{disk['id']}/{result['path']}"}
        return None

    def do_GET(self):
        try:
            parsed_path = urllib.parse.urlparse(self.path)
            path = parsed_path.path
            query = urllib.parse.parse_qs(parsed_path.query)

            if path == '/':
                self.serve_index()
            elif path == '/player':
                self.serve_player()
            elif path == '/viewer':
                self.serve_image_viewer()
            elif path == '/api/disks':
                self.serve_disks_api()
            elif path == '/api/content':
                disk_id = query.get('disk', [''])[0]
                folder_path = query.get('path', [''])[0]
                self.serve_content_api(disk_id, folder_path)
            elif path.startswith('/video/'):
                # 格式: /video/{disk_id}/{file_path}
                path_parts = path[7:].split('/', 1)
                if len(path_parts) == 2:
                    disk_id, filename = path_parts
                    self.serve_video(disk_id, urllib.parse.unquote(filename))
                else:
                    self.send_error(404, "Invalid video path")
            elif path.startswith('/image/'):
                # 格式: /image/{disk_id}/{file_path}
                path_parts = path[7:].split('/', 1)
                if len(path_parts) == 2:
                    disk_id, filename = path_parts
                    self.serve_image(disk_id, urllib.parse.unquote(filename))
                else:
                    self.send_error(404, "Invalid image path")
            elif path.startswith('/download/'):
                # 格式: /download/{disk_id}/{file_path}
                path_parts = path[10:].split('/', 1)
                if len(path_parts) == 2:
                    disk_id, filename = path_parts
                    self.serve_download(disk_id, urllib.parse.unquote(filename))
                else:
                    self.send_error(404, "Invalid download path")
            else:
                self.send_error(404, "File not found")
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass
        except Exception as e:
            print(f"Error handling request: {e}")

    def serve_index(self):
        """提供主页面"""
        config.get_available_disks()

        html_content = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>STONE PLAYER</title>
            <style>
                * {{ margin: 0; padding: 0; box-sizing: border-box; }}
                body {{ font-family: Arial, sans-serif; background: #f5f5f5; padding: 20px; }}
                .container {{ max-width: 1200px; margin: 0 auto; }}
                h1 {{ text-align: center; color: #333; margin-bottom: 20px; }}
                .disk-selector {{ background: white; padding: 15px 20px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }}
                .disk-selector select {{ padding: 8px 12px; border: 1px solid #ddd; border-radius: 4px; margin-right: 10px; }}
                .breadcrumb {{ background: white; padding: 10px 20px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }}
                .breadcrumb a {{ color: #007bff; text-decoration: none; margin-right: 5px; }}
                .breadcrumb a:hover {{ text-decoration: underline; }}
                .content-list {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }}
                .content-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 15px; margin-top: 20px; }}
                .image-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 20px; margin-top: 20px; }}
                .folder-item, .video-item, .image-item {{ background: #f8f9fa; padding: 15px; border-radius: 5px; text-align: center; cursor: pointer; border: 2px solid transparent; transition: all 0.3s; }}
                .folder-item:hover, .video-item:hover, .image-item:hover {{ background: #e9ecef; }}
                .folder-icon, .play-icon, .image-icon {{ font-size: 2rem; margin-bottom: 10px; display: block; }}
                .item-title {{ font-weight: bold; word-wrap: break-word; margin-bottom: 10px; }}
                .item-info {{ font-size: 0.9rem; color: #666; margin-bottom: 10px; }}
                .image-preview {{ width: 100%; max-height: 400px; object-fit: contain; border-radius: 8px; margin-bottom: 10px; border: 1px solid #ddd; }}
                .image-preview:hover {{ transform: scale(1.02); transition: transform 0.3s ease; }}
                button {{ background: #007bff; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer; margin: 5px; }}
                button:hover {{ background: #0056b3; }}
                .btn-download {{ background: #28a745; padding: 5px 10px; font-size: 0.8rem; }}
                .btn-download:hover {{ background: #218838; }}
                .btn-fullscreen {{ background: #17a2b8; padding: 5px 10px; font-size: 0.8rem; }}
                .btn-fullscreen:hover {{ background: #138496; }}
                .no-content {{ text-align: center; padding: 40px; color: #666; }}
                .disk-path {{ font-size: 0.9rem; color: #666; margin-left: 10px; }}
                .loading {{ text-align: center; padding: 20px; color: #666; }}
                .refresh-btn {{ background: #17a2b8; margin-bottom: 20px; }}
                .refresh-btn:hover {{ background: #138496; }}
                .content-section {{ margin-bottom: 30px; }}
                .section-title {{ color: #333; margin-bottom: 15px; padding-bottom: 5px; border-bottom: 2px solid #007bff; }}
                .fullscreen-overlay {{ display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.95); z-index: 9999; justify-content: center; align-items: center; }}
                .fullscreen-image {{ max-width: 95%; max-height: 95%; object-fit: contain; border-radius: 8px; }}
                .fullscreen-close {{ position: absolute; top: 20px; right: 20px; background: rgba(255,255,255,0.2); color: white; border: none; padding: 10px 15px; border-radius: 50%; cursor: pointer; font-size: 18px; }}
                .fullscreen-close:hover {{ background: rgba(255,255,255,0.4); }}
                .image-info-overlay {{ position: absolute; bottom: 20px; left: 20px; background: rgba(0,0,0,0.7); color: white; padding: 10px 15px; border-radius: 5px; }}
                @media (max-width: 768px) {{ 
                    body {{ padding: 10px; }}
                    .content-grid {{ grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; }}
                    .image-grid {{ grid-template-columns: 1fr; gap: 15px; }}
                    .image-preview {{ max-height: 300px; }}
                }}
                @media (min-width: 769px) and (max-width: 1024px) {{
                    .image-grid {{ grid-template-columns: 1fr 1fr; gap: 20px; }}
                }}
                @media (min-width: 1025px) {{
                    .image-grid {{ grid-template-columns: 1fr 1fr; gap: 25px; }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🎬 STONE PLAYER</h1>

                <div class="disk-selector">
                    <label>📀 选择硬盘:</label>
                    <select id="diskSelector" onchange="switchDisk()">
                        <!-- 硬盘选项将通过JavaScript加载 -->
                    </select>
                    <span class="disk-path" id="diskPath"></span>
                    <button onclick="location.reload()" class="refresh-btn">🔄 刷新</button>
                </div>

                <div class="breadcrumb">
                    <a href="#" onclick="navigateToFolder(''); return false;">🏠 根目录</a>
                    <span id="breadcrumbPath"></span>
                </div>

                <div class="content-list">
                    <div id="foldersSection" class="content-section" style="display: none;">
                        <h2 class="section-title">📁 文件夹</h2>
                        <div class="content-grid" id="foldersGrid"></div>
                    </div>

                    <div id="videosSection" class="content-section" style="display: none;">
                        <h2 class="section-title">🎬 视频文件</h2>
                        <div class="content-grid" id="videosGrid"></div>
                    </div>

                    <div id="imagesSection" class="content-section" style="display: none;">
                        <h2 class="section-title">🖼️ 图片文件</h2>
                        <div class="image-grid" id="imagesGrid"></div>
                    </div>

                    <div class="loading" id="loadingDiv">正在加载...</div>
                    <div class="no-content" id="noContentDiv" style="display: none;">
                        <h3>📁 此文件夹为空</h3>
                        <p>没有找到文件夹、视频或图片文件</p>
                    </div>
                </div>
            </div>

            <!-- 全屏图片查看器 -->
            <div class="fullscreen-overlay" id="fullscreenOverlay" onclick="closeFullscreen()">
                <button class="fullscreen-close" onclick="closeFullscreen()">✕</button>
                <img id="fullscreenImage" class="fullscreen-image" alt="全屏图片">
                <div class="image-info-overlay" id="imageInfoOverlay"></div>
            </div>

            <script>
                let currentFolder = '';
                let currentDisk = '';
                let disks = [];

                document.addEventListener('DOMContentLoaded', function() {{
                    loadDisks();

                    // 添加ESC键关闭全屏
                    document.addEventListener('keydown', function(e) {{
                        if (e.key === 'Escape') {{
                            closeFullscreen();
                        }}
                    }});
                }});

                function loadDisks() {{
                    fetch('/api/disks')
                        .then(response => response.json())
                        .then(data => {{
                            disks = data.disks;
                            updateDiskSelector();
                            if (disks.length > 0) {{
                                currentDisk = disks[0].id;
                                loadFolderContent('');
                            }}
                        }})
                        .catch(error => {{
                            console.error('Error loading disks:', error);
                            showError('无法加载硬盘列表');
                        }});
                }}

                function updateDiskSelector() {{
                    const selector = document.getElementById('diskSelector');
                    const diskPath = document.getElementById('diskPath');

                    selector.innerHTML = '';
                    disks.forEach(disk => {{
                        const option = document.createElement('option');
                        option.value = disk.id;
                        option.textContent = `${{disk.name}} (${{disk.id}})`;
                        selector.appendChild(option);
                    }});

                    if (disks.length > 0) {{
                        const selectedDisk = disks.find(d => d.id === currentDisk) || disks[0];
                        diskPath.textContent = selectedDisk.path;
                        selector.value = selectedDisk.id;
                    }}
                }}

                function switchDisk() {{
                    const selector = document.getElementById('diskSelector');
                    currentDisk = selector.value;
                    currentFolder = '';

                    const selectedDisk = disks.find(d => d.id === currentDisk);
                    document.getElementById('diskPath').textContent = selectedDisk.path;

                    loadFolderContent('');
                }}

                function loadFolderContent(folderPath) {{
                    showLoading();

                    fetch(`/api/content?disk=${{encodeURIComponent(currentDisk)}}&path=${{encodeURIComponent(folderPath)}}`)
                        .then(response => response.json())
                        .then(data => {{
                            currentFolder = folderPath;
                            updateBreadcrumb(folderPath);
                            updateContentDisplay(data);
                        }})
                        .catch(error => {{
                            console.error('Error loading content:', error);
                            showError('加载失败，请刷新重试');
                        }});
                }}

                function updateBreadcrumb(path) {{
                    const breadcrumbPath = document.getElementById('breadcrumbPath');
                    if (!path) {{
                        breadcrumbPath.innerHTML = '';
                        return;
                    }}

                    const parts = path.split('/').filter(p => p);
                    let currentPath = '';
                    let breadcrumbs = [];

                    for (let part of parts) {{
                        currentPath += (currentPath ? '/' : '') + part;
                        breadcrumbs.push(`<a href="#" onclick="navigateToFolder('${{currentPath}}'); return false;"> / ${{part}}</a>`);
                    }}

                    breadcrumbPath.innerHTML = breadcrumbs.join('');
                }}

                function updateContentDisplay(data) {{
                    hideLoading();

                    if (data.folders.length === 0 && data.videos.length === 0 && data.images.length === 0) {{
                        showNoContent();
                        return;
                    }}

                    updateFoldersGrid(data.folders);
                    updateVideosGrid(data.videos);
                    updateImagesGrid(data.images);
                }}

                function updateFoldersGrid(folders) {{
                    const section = document.getElementById('foldersSection');
                    const grid = document.getElementById('foldersGrid');

                    if (folders.length === 0) {{
                        section.style.display = 'none';
                        return;
                    }}

                    section.style.display = 'block';
                    let html = '';

                    folders.forEach(folder => {{
                        const totalCount = (folder.video_count || 0) + (folder.image_count || 0);
                        html += `
                        <div class="folder-item" onclick="navigateToFolder('${{folder.path}}')">
                            <div class="folder-icon">📁</div>
                            <div class="item-title">${{folder.name}}</div>
                            <div class="item-info">${{folder.video_count || 0}} 视频, ${{folder.image_count || 0}} 图片</div>
                        </div>
                        `;
                    }});

                    grid.innerHTML = html;
                }}

                function updateVideosGrid(videos) {{
                    const section = document.getElementById('videosSection');
                    const grid = document.getElementById('videosGrid');

                    if (videos.length === 0) {{
                        section.style.display = 'none';
                        return;
                    }}

                    section.style.display = 'block';
                    let html = '';

                    videos.forEach(video => {{
                        html += `
                        <div class="video-item" onclick="playVideo('${{video.path}}')">
                            <div class="play-icon">▶️</div>
                            <div class="item-title">${{video.name}}</div>
                            <button onclick="event.stopPropagation(); downloadSingle('${{video.path}}')" class="btn-download">下载</button>
                        </div>
                        `;
                    }});

                    grid.innerHTML = html;
                }}

                function updateImagesGrid(images) {{
                    const section = document.getElementById('imagesSection');
                    const grid = document.getElementById('imagesGrid');

                    if (images.length === 0) {{
                        section.style.display = 'none';
                        return;
                    }}

                    section.style.display = 'block';
                    let html = '';

                    images.forEach(image => {{
                        const imageUrl = `/image/${{currentDisk}}/${{encodeURIComponent(image.path)}}`;
                        html += `
                        <div class="image-item">
                            <img src="${{imageUrl}}" alt="${{image.name}}" class="image-preview" loading="lazy" onclick="openFullscreen(this, '${{image.name}}')">
                            <div class="item-title">${{image.name}}</div>
                            <button onclick="openFullscreen(document.querySelector('img[alt=\\\"${{image.name}}\\\"]'), '${{image.name}}')" class="btn-fullscreen">全屏</button>
                            <button onclick="downloadSingle('${{image.path}}')" class="btn-download">下载</button>
                        </div>
                        `;
                    }});

                    grid.innerHTML = html;
                }}

                function openFullscreen(imgElement, imageName) {{
                    const overlay = document.getElementById('fullscreenOverlay');
                    const fullscreenImg = document.getElementById('fullscreenImage');
                    const infoOverlay = document.getElementById('imageInfoOverlay');

                    fullscreenImg.src = imgElement.src;
                    fullscreenImg.alt = imageName;

                    // 显示图片信息
                    infoOverlay.innerHTML = `
                        <strong>${{imageName}}</strong><br>
                        <span id="fullscreenDimensions">加载中...</span><br>
                        <span id="fullscreenFileSize">加载中...</span>
                    `;

                    overlay.style.display = 'flex';
                    document.body.style.overflow = 'hidden';

                    // 获取图片信息
                    fullscreenImg.onload = function() {{
                        document.getElementById('fullscreenDimensions').textContent = 
                            `尺寸: ${{this.naturalWidth}} × ${{this.naturalHeight}} 像素`;

                        // 获取文件大小
                        fetch(this.src, {{ method: 'HEAD' }})
                            .then(response => {{
                                const contentLength = response.headers.get('Content-Length');
                                if (contentLength) {{
                                    const sizeInBytes = parseInt(contentLength);
                                    document.getElementById('fullscreenFileSize').textContent = 
                                        `大小: ${{formatFileSize(sizeInBytes)}}`;
                                }}
                            }})
                            .catch(() => {{
                                document.getElementById('fullscreenFileSize').textContent = '大小: 未知';
                            }});
                    }};
                }}

                function closeFullscreen() {{
                    const overlay = document.getElementById('fullscreenOverlay');
                    overlay.style.display = 'none';
                    document.body.style.overflow = 'auto';
                }}

                function formatFileSize(bytes) {{
                    if (bytes === 0) return '0 Bytes';
                    const k = 1024;
                    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
                    const i = Math.floor(Math.log(bytes) / Math.log(k));
                    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
                }}

                function showLoading() {{
                    document.getElementById('loadingDiv').style.display = 'block';
                    document.getElementById('noContentDiv').style.display = 'none';
                    document.getElementById('foldersSection').style.display = 'none';
                    document.getElementById('videosSection').style.display = 'none';
                    document.getElementById('imagesSection').style.display = 'none';
                }}

                function hideLoading() {{
                    document.getElementById('loadingDiv').style.display = 'none';
                    document.getElementById('noContentDiv').style.display = 'none';
                }}

                function showNoContent() {{
                    document.getElementById('noContentDiv').style.display = 'block';
                    document.getElementById('foldersSection').style.display = 'none';
                    document.getElementById('videosSection').style.display = 'none';
                    document.getElementById('imagesSection').style.display = 'none';
                }}

                function showError(message) {{
                    hideLoading();
                    document.getElementById('foldersSection').style.display = 'none';
                    document.getElementById('videosSection').style.display = 'none';
                    document.getElementById('imagesSection').style.display = 'none';
                    document.getElementById('noContentDiv').innerHTML = `<div class="no-content">${{message}}</div>`;
                    document.getElementById('noContentDiv').style.display = 'block';
                }}

                function navigateToFolder(folderPath) {{
                    loadFolderContent(folderPath);
                }}

                function playVideo(videoPath) {{
                    const playerUrl = `/player?disk=${{encodeURIComponent(currentDisk)}}&video=${{encodeURIComponent(videoPath)}}`;
                    window.open(playerUrl, '_blank');
                }}

                function downloadSingle(filePath) {{
                    window.open(`/download/${{currentDisk}}/${{encodeURIComponent(filePath)}}`);
                }}
            </script>
        </body>
        </html>
        """

        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(html_content.encode('utf-8'))))
        self.end_headers()
        self.wfile.write(html_content.encode('utf-8'))

    def serve_player(self):
        """提供视频播放页面"""
        parsed_path = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(parsed_path.query)

        disk_id = query.get('disk', [''])[0]
        video_path = query.get('video', [''])[0]

        if not disk_id or not video_path:
            self.send_error(400, "Missing disk or video parameter")
            return

        # 验证文件是否存在
        disk_path = config.get_disk_path(disk_id)
        if not disk_path:
            self.send_error(404, "Disk not found")
            return

        full_video_path = os.path.join(disk_path, video_path)
        if not os.path.exists(full_video_path):
            self.send_error(404, "Video file not found")
            return

        video_name = os.path.basename(video_path)
        video_url = f"/video/{disk_id}/{video_path}"

        html_content = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{video_name} - STONE PLAYER</title>
            <style>
                * {{ margin: 0; padding: 0; box-sizing: border-box; }}
                body {{ font-family: Arial, sans-serif; background: #000; color: white; }}
                .container {{ max-width: 1200px; margin: 0 auto; padding: 20px; }}
                .header {{ background: rgba(255,255,255,0.1); padding: 15px 20px; border-radius: 8px; margin-bottom: 20px; }}
                .header h1 {{ color: #fff; margin-bottom: 10px; }}
                .header .video-info {{ color: #ccc; }}
                .video-container {{ background: rgba(255,255,255,0.05); padding: 20px; border-radius: 8px; text-align: center; }}
                video {{ width: 100%; max-width: 1000px; height: auto; border-radius: 8px; }}
                .controls {{ margin-top: 20px; text-align: center; }}
                .video-controls {{ margin-bottom: 15px; }}
                .time-controls {{ display: inline-flex; align-items: center; gap: 10px; margin-bottom: 15px; }}
                .time-controls button {{ background: #ffc107; color: #000; font-weight: bold; }}
                .time-controls button:hover {{ background: #e0a800; }}
                .time-display {{ background: rgba(255,255,255,0.1); padding: 8px 15px; border-radius: 5px; font-family: monospace; font-size: 16px; }}
                button {{ background: #007bff; color: white; border: none; padding: 10px 20px; border-radius: 5px; cursor: pointer; margin: 0 5px; font-size: 16px; }}
                button:hover {{ background: #0056b3; }}
                .btn-download {{ background: #28a745; }}
                .btn-download:hover {{ background: #218838; }}
                .btn-back {{ background: #6c757d; }}
                .btn-back:hover {{ background: #545b62; }}
                .btn-step {{ background: #17a2b8; min-width: 60px; }}
                .btn-step:hover {{ background: #138496; }}
                @media (max-width: 768px) {{ 
                    body {{ padding: 10px; }}
                    .controls button {{ margin: 3px; padding: 8px 12px; font-size: 14px; }}
                    .time-controls {{ flex-wrap: wrap; }}
                    .btn-step {{ min-width: 50px; padding: 6px 10px; }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🎬 STONE PLAYER</h1>
                    <div class="video-info">
                        <strong>正在播放:</strong> {video_name}<br>
                        <strong>硬盘:</strong> {disk_id} | <strong>路径:</strong> {video_path}
                    </div>
                </div>

                <div class="video-container">
                    <video id="mainVideo" controls autoplay>
                        <source src="{video_url}" type="video/mp4">
                        您的浏览器不支持视频播放。
                    </video>

                    <div class="controls">
                        <div class="video-controls">
                            <div class="time-controls">
                                <button onclick="skipTime(-3)" class="btn-step">⏪ -3s</button>
                                <button onclick="togglePlayPause()" id="playPauseBtn">⏸️ 暂停</button>
                                <button onclick="skipTime(3)" class="btn-step">⏩ +3s</button>
                                <div class="time-display" id="timeDisplay">00:00 / 00:00</div>
                            </div>
                        </div>

                        <div class="main-controls">
                            <button onclick="history.back()" class="btn-back">⬅️ 返回</button>
                            <button onclick="downloadVideo()" class="btn-download">📥 下载视频</button>
                            <button onclick="window.close()" class="btn-close">❌ 关闭窗口</button>
                        </div>
                    </div>
                </div>
            </div>

            <script>
                const diskId = '{disk_id}';
                const videoPath = '{video_path}';
                const video = document.getElementById('mainVideo');
                const playPauseBtn = document.getElementById('playPauseBtn');
                const timeDisplay = document.getElementById('timeDisplay');

                // 视频控制函数
                function skipTime(seconds) {{
                    video.currentTime += seconds;
                    // 确保时间在有效范围内
                    if (video.currentTime < 0) video.currentTime = 0;
                    if (video.currentTime > video.duration) video.currentTime = video.duration;
                }}

                function togglePlayPause() {{
                    if (video.paused) {{
                        video.play();
                        playPauseBtn.textContent = '⏸️ 暂停';
                    }} else {{
                        video.pause();
                        playPauseBtn.textContent = '▶️ 播放';
                    }}
                }}

                function formatTime(seconds) {{
                    if (isNaN(seconds)) return '00:00';
                    const minutes = Math.floor(seconds / 60);
                    const secs = Math.floor(seconds % 60);
                    return `${{minutes.toString().padStart(2, '0')}}:${{secs.toString().padStart(2, '0')}}`;
                }}

                function updateTimeDisplay() {{
                    const current = formatTime(video.currentTime);
                    const duration = formatTime(video.duration);
                    timeDisplay.textContent = `${{current}} / ${{duration}}`;
                }}

                // 键盘快捷键支持
                document.addEventListener('keydown', function(event) {{
                    // 防止在输入框中触发
                    if (event.target.tagName === 'INPUT' || event.target.tagName === 'TEXTAREA') return;

                    switch(event.code) {{
                        case 'Space':
                            event.preventDefault();
                            togglePlayPause();
                            break;
                        case 'ArrowLeft':
                            event.preventDefault();
                            skipTime(-3);
                            break;
                        case 'ArrowRight':
                            event.preventDefault();
                            skipTime(3);
                            break;
                        case 'KeyA':
                            event.preventDefault();
                            skipTime(-3);
                            break;
                        case 'KeyD':
                            event.preventDefault();
                            skipTime(3);
                            break;
                    }}
                }});

                // 视频事件监听
                video.addEventListener('play', function() {{
                    playPauseBtn.textContent = '⏸️ 暂停';
                }});

                video.addEventListener('pause', function() {{
                    playPauseBtn.textContent = '▶️ 播放';
                }});

                video.addEventListener('timeupdate', updateTimeDisplay);
                video.addEventListener('loadedmetadata', updateTimeDisplay);

                function downloadVideo() {{
                    window.open(`/download/${{encodeURIComponent(diskId)}}/${{encodeURIComponent(videoPath)}}`);
                }}

                // 设置页面标题为视频名称
                document.title = '{video_name} - STONE PLAYER';

                // 页面加载完成后的初始化
                document.addEventListener('DOMContentLoaded', function() {{
                    updateTimeDisplay();
                    console.log('播放器已加载，支持以下快捷键:');
                    console.log('空格键: 播放/暂停');
                    console.log('左箭头/A键: 后退3秒');
                    console.log('右箭头/D键: 前进3秒');
                }});
            </script>
        </body>
        </html>
        """

        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(html_content.encode('utf-8'))))
        self.end_headers()
        self.wfile.write(html_content.encode('utf-8'))

    def serve_disks_api(self):
        """提供硬盘列表API"""
        available_disks = config.get_available_disks()
        response = json.dumps({"disks": available_disks}, ensure_ascii=False)
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(response.encode('utf-8'))))
        self.end_headers()
        self.wfile.write(response.encode('utf-8'))

    def serve_content_api(self, disk_id, folder_path):
        """提供内容API"""
        content = self.get_folder_content(disk_id, folder_path)
        response = json.dumps(content, ensure_ascii=False)

        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(response.encode('utf-8'))))
        self.end_headers()
        self.wfile.write(response.encode('utf-8'))

    def serve_video(self, disk_id, filename):
        """视频流服务"""
        disk_path = config.get_disk_path(disk_id)
        if not disk_path:
            self.send_error(404, "Disk not found")
            return

        video_path = os.path.join(disk_path, filename)

        if not os.path.exists(video_path):
            self.send_error(404, "Video file not found")
            return

        try:
            file_size = os.path.getsize(video_path)
            range_header = self.headers.get('Range')

            mime_type = mimetypes.guess_type(video_path)[0]
            if not mime_type:
                mime_type = 'video/mp4'

            if range_header:
                self.serve_range_request(video_path, file_size, range_header, mime_type)
            else:
                self.serve_full_file(video_path, file_size, mime_type)
        except Exception as e:
            print(f"Error serving video {filename}: {e}")

    def serve_range_request(self, video_path, file_size, range_header, mime_type):
        """处理Range请求 - 优化大文件传输"""
        try:
            range_match = range_header.replace('bytes=', '').split('-')
            byte_start = int(range_match[0]) if range_match[0] else 0
            byte_end = int(range_match[1]) if range_match[1] else file_size - 1

            byte_start = max(0, byte_start)
            byte_end = min(byte_end, file_size - 1)
            content_length = byte_end - byte_start + 1

            self.send_response(206)
            self.send_header('Content-Type', mime_type)
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Content-Range', f'bytes {byte_start}-{byte_end}/{file_size}')
            self.send_header('Content-Length', str(content_length))
            # 添加缓存控制头
            self.send_header('Cache-Control', 'public, max-age=3600')
            self.end_headers()

            # 动态调整chunk size基于请求大小
            dynamic_chunk_size = min(
                config.config['settings']['max_chunk_size'],  # 最大1GB
                max(
                    config.chunk_size,  # 最小32MB
                    min(content_length // 10, config.config['settings']['read_buffer_size'])  # 根据内容大小调整
                )
            )

            with open(video_path, 'rb') as f:
                f.seek(byte_start)
                remaining = content_length

                while remaining > 0:
                    chunk_size = min(dynamic_chunk_size, remaining)
                    try:
                        data = f.read(chunk_size)
                        if not data:
                            break
                        self.wfile.write(data)
                        remaining -= len(data)
                    except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
                        break

        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass
        except Exception as e:
            print(f"Error serving range request: {e}")

    def serve_full_file(self, video_path, file_size, mime_type):
        """提供完整文件 - 优化大文件传输"""
        try:
            self.send_response(200)
            self.send_header('Content-Type', mime_type)
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Content-Length', str(file_size))
            # 添加缓存控制头
            self.send_header('Cache-Control', 'public, max-age=3600')
            self.end_headers()

            # 对于大文件使用更大的chunk size
            dynamic_chunk_size = min(
                config.config['settings']['max_chunk_size'],  # 最大1GB
                max(
                    config.chunk_size,  # 最小32MB
                    min(file_size // 10, config.config['settings']['read_buffer_size'])  # 根据文件大小调整
                )
            )

            with open(video_path, 'rb') as f:
                while True:
                    try:
                        data = f.read(dynamic_chunk_size)
                        if not data:
                            break
                        self.wfile.write(data)
                    except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
                        break

        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass
        except Exception as e:
            print(f"Error serving full file: {e}")

    def serve_download(self, disk_id, filename):
        """提供文件下载 - 优化大文件下载"""
        disk_path = config.get_disk_path(disk_id)
        if not disk_path:
            self.send_error(404, "Disk not found")
            return

        # 处理文件名，确保正确的路径分隔符
        filename = filename.replace('/', os.sep)
        video_path = os.path.join(disk_path, filename)

        if not os.path.exists(video_path):
            self.send_error(404, "File not found")
            return

        try:
            file_size = os.path.getsize(video_path)
            # 获取文件名用于下载
            download_filename = os.path.basename(video_path)

            self.send_response(200)
            self.send_header('Content-Type', 'application/octet-stream')
            self.send_header('Content-Disposition', f'attachment; filename="{download_filename}"')
            self.send_header('Content-Length', str(file_size))
            # 添加下载优化头
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Cache-Control', 'no-cache')
            self.end_headers()

            # 下载使用最大chunk size以提高速度
            download_chunk_size = min(
                config.config['settings']['max_chunk_size'],  # 最大1GB
                max(
                    config.config['settings']['read_buffer_size'],  # 最小128MB
                    file_size // 5  # 文件大小的1/5，但不超过最大值
                )
            )

            with open(video_path, 'rb') as f:
                while True:
                    try:
                        data = f.read(download_chunk_size)
                        if not data:
                            break
                        self.wfile.write(data)
                    except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
                        break
                    except (IOError, OSError):
                        break

        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass
        except Exception as e:
            print(f"Error serving download: {e}")

    def serve_image_viewer(self):
        """提供图片查看页面"""
        parsed_path = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(parsed_path.query)

        disk_id = query.get('disk', [''])[0]
        image_path = query.get('image', [''])[0]

        if not disk_id or not image_path:
            self.send_error(400, "Missing disk or image parameter")
            return

        # 验证文件是否存在
        disk_path = config.get_disk_path(disk_id)
        if not disk_path:
            self.send_error(404, "Disk not found")
            return

        full_image_path = os.path.join(disk_path, image_path)
        if not os.path.exists(full_image_path):
            self.send_error(404, "Image file not found")
            return

        image_name = os.path.basename(image_path)
        image_url = f"/image/{disk_id}/{image_path}"

        html_content = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{image_name} - STONE VIEWER</title>
            <style>
                * {{ margin: 0; padding: 0; box-sizing: border-box; }}
                body {{ font-family: Arial, sans-serif; background: #000; color: white; }}
                .container {{ max-width: 1200px; margin: 0 auto; padding: 20px; }}
                .header {{ background: rgba(255,255,255,0.1); padding: 15px 20px; border-radius: 8px; margin-bottom: 20px; }}
                .header h1 {{ color: #fff; margin-bottom: 10px; }}
                .header .image-info {{ color: #ccc; }}
                .image-container {{ background: rgba(255,255,255,0.05); padding: 20px; border-radius: 8px; text-align: center; }}
                .main-image {{ max-width: 100%; max-height: 80vh; border-radius: 8px; box-shadow: 0 4px 20px rgba(255,255,255,0.1); }}
                .controls {{ margin-top: 20px; text-align: center; }}
                button {{ background: #007bff; color: white; border: none; padding: 10px 20px; border-radius: 5px; cursor: pointer; margin: 0 5px; font-size: 16px; }}
                button:hover {{ background: #0056b3; }}
                .btn-download {{ background: #28a745; }}
                .btn-download:hover {{ background: #218838; }}
                .btn-back {{ background: #6c757d; }}
                .btn-back:hover {{ background: #545b62; }}
                .image-info-details {{ background: rgba(255,255,255,0.1); padding: 15px; border-radius: 8px; margin-top: 20px; text-align: left; }}
                .info-row {{ margin-bottom: 8px; }}
                @media (max-width: 768px) {{ 
                    body {{ padding: 10px; }}
                    .controls button {{ margin: 3px; padding: 8px 12px; font-size: 14px; }}
                    .main-image {{ max-height: 70vh; }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🖼️ STONE VIEWER</h1>
                    <div class="image-info">
                        <strong>正在查看:</strong> {image_name}<br>
                        <strong>硬盘:</strong> {disk_id} | <strong>路径:</strong> {image_path}
                    </div>
                </div>

                <div class="image-container">
                    <img id="mainImage" src="{image_url}" alt="{image_name}" class="main-image" onload="updateImageInfo()">

                    <div class="controls">
                        <button onclick="history.back()" class="btn-back">⬅️ 返回</button>
                        <button onclick="downloadImage()" class="btn-download">📥 下载图片</button>
                        <button onclick="window.close()" class="btn-close">❌ 关闭窗口</button>
                    </div>

                    <div class="image-info-details" id="imageDetails">
                        <div class="info-row"><strong>文件名:</strong> {image_name}</div>
                        <div class="info-row"><strong>尺寸:</strong> <span id="imageDimensions">加载中...</span></div>
                        <div class="info-row"><strong>文件大小:</strong> <span id="fileSize">加载中...</span></div>
                    </div>
                </div>
            </div>

            <script>
                const diskId = '{disk_id}';
                const imagePath = '{image_path}';

                function updateImageInfo() {{
                    const img = document.getElementById('mainImage');
                    const dimensionsSpan = document.getElementById('imageDimensions');

                    dimensionsSpan.textContent = `${{img.naturalWidth}} × ${{img.naturalHeight}} 像素`;

                    // 获取文件大小
                    fetch(img.src, {{ method: 'HEAD' }})
                        .then(response => {{
                            const contentLength = response.headers.get('Content-Length');
                            if (contentLength) {{
                                const sizeInBytes = parseInt(contentLength);
                                const fileSizeSpan = document.getElementById('fileSize');
                                fileSizeSpan.textContent = formatFileSize(sizeInBytes);
                            }}
                        }})
                        .catch(error => {{
                            console.error('Error getting file size:', error);
                            document.getElementById('fileSize').textContent = '未知';
                        }});
                }}

                function formatFileSize(bytes) {{
                    if (bytes === 0) return '0 Bytes';
                    const k = 1024;
                    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
                    const i = Math.floor(Math.log(bytes) / Math.log(k));
                    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
                }}

                function downloadImage() {{
                    window.open(`/download/${{encodeURIComponent(diskId)}}/${{encodeURIComponent(imagePath)}}`);
                }}

                // 键盘快捷键支持
                document.addEventListener('keydown', function(event) {{
                    switch(event.code) {{
                        case 'Escape':
                            window.close();
                            break;
                        case 'KeyS':
                            if (event.ctrlKey) {{
                                event.preventDefault();
                                downloadImage();
                            }}
                            break;
                    }}
                }});

                // 设置页面标题
                document.title = '{image_name} - STONE VIEWER';

                console.log('图片查看器已加载，支持以下快捷键:');
                console.log('ESC键: 关闭窗口');
                console.log('Ctrl+S: 下载图片');
            </script>
        </body>
        </html>
        """

        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(html_content.encode('utf-8'))))
        self.end_headers()
        self.wfile.write(html_content.encode('utf-8'))

    def serve_image(self, disk_id, filename):
        """图片服务"""
        disk_path = config.get_disk_path(disk_id)
        if not disk_path:
            self.send_error(404, "Disk not found")
            return

        image_path = os.path.join(disk_path, filename)

        if not os.path.exists(image_path):
            self.send_error(404, "Image file not found")
            return

        try:
            # 获取MIME类型
            mime_type = mimetypes.guess_type(image_path)[0]
            if not mime_type or not mime_type.startswith('image/'):
                mime_type = 'image/jpeg'  # 默认MIME类型

            file_size = os.path.getsize(image_path)

            self.send_response(200)
            self.send_header('Content-Type', mime_type)
            self.send_header('Content-Length', str(file_size))
            self.send_header('Cache-Control', 'public, max-age=3600')
            self.end_headers()

            # 对于图片文件，使用较小的chunk size即可
            chunk_size = min(config.chunk_size, 1024 * 1024)  # 1MB chunk for images

            with open(image_path, 'rb') as f:
                while True:
                    try:
                        data = f.read(chunk_size)
                        if not data:
                            break
                        self.wfile.write(data)
                    except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
                        break

        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass
        except Exception as e:
            print(f"Error serving image {filename}: {e}")


def get_local_ip():
    """获取本机IP地址"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"


def main():
    print("=" * 60)
    print("🎬 多硬盘视频服务器 (高性能版)")
    print("=" * 60)
    print(f"📁 配置文件: {CONFIG_FILE}")
    print(f"⚡ 最大线程数: {config.config['settings']['max_threads']}")
    print(f"💾 默认块大小: {config.chunk_size // (1024 * 1024)}MB")
    print(f"🚀 最大块大小: {config.config['settings']['max_chunk_size'] // (1024 * 1024 * 1024)}GB")
    print(f"📦 读取缓冲区: {config.config['settings']['read_buffer_size'] // (1024 * 1024)}MB")

    available_disks = config.get_available_disks()
    print(f"💾 可用硬盘数量: {len(available_disks)}")
    for disk in available_disks:
        print(f"   {disk['name']}: {disk['path']}")

    if not available_disks:
        print("⚠️  没有可用的视频目录！请检查配置文件")
        return

    local_ip = get_local_ip()
    port = 8080

    print()
    print("🌐 访问地址:")
    print(f"   本地: http://localhost:{port}")
    print(f"   局域网: http://{local_ip}:{port}")
    print("=" * 60)

    try:
        server = ThreadingHTTPServer(('0.0.0.0', port), HighPerformanceVideoHandler)
        print(f"🚀 服务器启动成功，监听端口 {port}")
        print("   按 Ctrl+C 停止服务器")
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 服务器已停止")
    except Exception as e:
        print(f"\n❌服务器启动失败: {e}")


if __name__ == '__main__':
    main()
