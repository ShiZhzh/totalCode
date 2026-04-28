import json
import mimetypes
import os
import socket
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn

# 配置文件路径
CONFIG_FILE = os.path.join(os.path.dirname(__file__), 'config.json')

# 默认配置
DEFAULT_CONFIG = {
    "video_disks": [
        {
            "id": "default",
            "name": "默认视频目录",
            "path": os.path.join(os.path.dirname(__file__), 'video')
        }
    ],
    "settings": {
        "chunk_size": 262144,
        "default_disk": "default",
        "enable_thumbnails": False,
        "max_folder_depth": 10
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

class HighPerformanceVideoHandler(BaseHTTPRequestHandler):
    timeout = 60

    def log_message(self, format, *args):
        message = format % args
        if "/video/" in message or "/api/" in message:
            print(f"[{self.address_string()}] {message}")

    def get_folder_content(self, disk_id, folder_path=""):
        """获取指定硬盘和文件夹的内容"""
        disk_path = config.get_disk_path(disk_id)
        if not disk_path or not os.path.exists(disk_path):
            return {"folders": [], "videos": []}

        full_path = os.path.join(disk_path, folder_path) if folder_path else disk_path

        if not os.path.exists(full_path):
            return {"folders": [], "videos": []}

        video_extensions = ['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v']
        folders = []
        videos = []

        try:
            for item in os.listdir(full_path):
                item_path = os.path.join(full_path, item)
                relative_path = os.path.join(folder_path, item).replace('\\', '/') if folder_path else item

                if os.path.isdir(item_path):
                    # 统计文件夹中的视频数量
                    video_count = self.count_videos_in_folder(item_path)
                    folders.append({
                        "name": item,
                        "path": relative_path,
                        "video_count": video_count
                    })
                elif os.path.isfile(item_path) and any(item.lower().endswith(ext) for ext in video_extensions):
                    if os.path.getsize(item_path) > 0:
                        videos.append({
                            "name": item,
                            "path": relative_path
                        })
        except Exception as e:
            print(f"Error scanning folder {full_path}: {e}")

        # 按名称排序
        folders.sort(key=lambda x: x['name'].lower())
        videos.sort(key=lambda x: x['name'].lower())

        return {"folders": folders, "videos": videos}

    def count_videos_in_folder(self, folder_path):
        """递归统计文件夹中的视频文件数量"""
        count = 0
        video_extensions = ['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v']

        try:
            for root, dirs, files in os.walk(folder_path):
                for file in files:
                    if any(file.lower().endswith(ext) for ext in video_extensions):
                        file_path = os.path.join(root, file)
                        if os.path.getsize(file_path) > 0:
                            count += 1
        except Exception:
            pass

        return count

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
        available_disks = config.get_available_disks()
        first_video = None

        # 查找第一个可用的视频
        for disk in available_disks:
            content = self.get_folder_content(disk['id'])
            if content['videos']:
                first_video = {
                    "name": content['videos'][0]['name'],
                    "path": f"{disk['id']}/{content['videos'][0]['path']}"
                }
                break

        html_content = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>多硬盘视频播放器</title>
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
                .video-player {{ background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }}
                video {{ width: 100%; max-width: 800px; height: auto; display: block; margin: 0 auto; }}
                .video-info {{ text-align: center; margin-top: 15px; }}
                .content-list {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }}
                .content-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 15px; margin-top: 20px; }}
                .folder-item, .video-item {{ background: #f8f9fa; padding: 15px; border-radius: 5px; text-align: center; cursor: pointer; border: 2px solid transparent; transition: all 0.3s; }}
                .folder-item:hover, .video-item:hover {{ background: #e9ecef; }}
                .video-item.active {{ background: #007bff; color: white; }}
                .folder-icon, .play-icon {{ font-size: 2rem; margin-bottom: 10px; display: block; }}
                .item-title {{ font-weight: bold; word-wrap: break-word; margin-bottom: 10px; }}
                .item-info {{ font-size: 0.9rem; color: #666; margin-bottom: 10px; }}
                .video-item.active .item-info {{ color: rgba(255,255,255,0.8); }}
                button {{ background: #007bff; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer; margin: 5px; }}
                button:hover {{ background: #0056b3; }}
                .btn-download {{ background: #28a745; padding: 5px 10px; font-size: 0.8rem; }}
                .btn-download:hover {{ background: #218838; }}
                .no-content {{ text-align: center; padding: 40px; color: #666; }}
                .disk-path {{ font-size: 0.9rem; color: #666; margin-left: 10px; }}
                .loading {{ text-align: center; padding: 20px; color: #666; }}
                @media (max-width: 768px) {{ 
                    body {{ padding: 10px; }}
                    .content-grid {{ grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🎬 多硬盘视频播放器</h1>
                
                <div class="disk-selector">
                    <label>📀 选择硬盘:</label>
                    <select id="diskSelector" onchange="switchDisk()">
                        <!-- 硬盘选项将通过JavaScript加载 -->
                    </select>
                    <span class="disk-path" id="diskPath"></span>
                </div>
                
                <div class="breadcrumb">
                    <a href="#" onclick="navigateToFolder(''); return false;">🏠 根目录</a>
                    <span id="breadcrumbPath"></span>
                </div>
                
                {f'''
                <div class="video-player">
                    <video id="mainVideo" controls>
                        <source src="/video/{first_video['path']}" type="video/mp4">
                        您的浏览器不支持视频播放。
                    </video>
                    <div class="video-info">
                        <h3 id="currentVideoName">{first_video['name']}</h3>
                        <button onclick="downloadVideo()">📥 下载当前视频</button>
                        <button onclick="location.reload()">🔄 刷新</button>
                    </div>
                </div>
                ''' if first_video else ''}
                
                <div class="content-list">
                    <h2 id="contentTitle">📋 内容列表</h2>
                    <div class="content-grid" id="contentGrid">
                        <div class="loading">正在加载...</div>
                    </div>
                </div>
            </div>

            <script>
                let currentVideo = '{first_video['path'] if first_video else ''}';
                let currentFolder = '';
                let currentDisk = '';
                let disks = [];

                document.addEventListener('DOMContentLoaded', function() {{
                    loadDisks();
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
                            document.getElementById('contentGrid').innerHTML = '<div class="no-content">无法加载硬盘列表</div>';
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
                    document.getElementById('contentGrid').innerHTML = '<div class="loading">正在加载...</div>';
                    
                    fetch(`/api/content?disk=${{encodeURIComponent(currentDisk)}}&path=${{encodeURIComponent(folderPath)}}`)
                        .then(response => response.json())
                        .then(data => {{
                            currentFolder = folderPath;
                            updateBreadcrumb(folderPath);
                            updateContentGrid(data);
                        }})
                        .catch(error => {{
                            console.error('Error loading content:', error);
                            document.getElementById('contentGrid').innerHTML = '<div class="no-content">加载失败，请刷新重试</div>';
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

                function updateContentGrid(data) {{
                    const grid = document.getElementById('contentGrid');
                    const title = document.getElementById('contentTitle');
                    
                    if (data.folders.length === 0 && data.videos.length === 0) {{
                        grid.innerHTML = '<div class="no-content"><h3>📁 此文件夹为空</h3><p>没有找到文件夹或视频文件</p></div>';
                        title.textContent = '📋 内容列表 (空)';
                        return;
                    }}
                    
                    let html = '';
                    
                    data.folders.forEach(folder => {{
                        html += `
                        <div class="folder-item" onclick="navigateToFolder('${{folder.path}}')">
                            <div class="folder-icon">📁</div>
                            <div class="item-title">${{folder.name}}</div>
                            <div class="item-info">${{folder.video_count}} 个视频</div>
                        </div>
                        `;
                    }});
                    
                    data.videos.forEach(video => {{
                        const isActive = video.path === currentVideo.split('/').slice(1).join('/');
                        html += `
                        <div class="video-item ${{isActive ? 'active' : ''}}" onclick="playVideo('${{video.path}}')">
                            <div class="play-icon">▶️</div>
                            <div class="item-title">${{video.name}}</div>
                            <button onclick="event.stopPropagation(); downloadSingle('${{video.path}}')" class="btn-download">下载</button>
                        </div>
                        `;
                    }});
                    
                    grid.innerHTML = html;
                    title.textContent = `📋 内容列表 (${{data.folders.length}} 个文件夹, ${{data.videos.length}} 个视频)`;
                }}

                function navigateToFolder(folderPath) {{
                    loadFolderContent(folderPath);
                }}

                function playVideo(videoPath) {{
                    const video = document.getElementById('mainVideo');
                    const videoName = document.getElementById('currentVideoName');
                    
                    if (video && videoName) {{
                        video.src = `/video/${{currentDisk}}/${{encodeURIComponent(videoPath)}}`;
                        videoName.textContent = videoPath.split('/').pop();
                        currentVideo = `${{currentDisk}}/${{videoPath}}`;
                    }}
                    
                    document.querySelectorAll('.video-item').forEach(item => {{
                        item.classList.remove('active');
                    }});
                    event.currentTarget.classList.add('active');
                }}

                function downloadVideo() {{
                    if (currentVideo) {{
                        window.open(`/download/${{encodeURIComponent(currentVideo)}}`);
                    }}
                }}

                function downloadSingle(videoPath) {{
                    window.open(`/download/${{currentDisk}}/${{encodeURIComponent(videoPath)}}`);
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

        # 防止路径穿越
        filename = filename.replace('..', '').replace('\\', '/').lstrip('/')
        video_path = os.path.join(disk_path, filename)

        if not os.path.exists(video_path):
            self.send_error(404, "Video file not found")
            return

        try:
            file_size = os.path.getsize(video_path)
            range_header = self.headers.get('Range')

            # 强制 mp4 为 video/mp4
            mime_type = mimetypes.guess_type(video_path)[0]
            if not mime_type or video_path.lower().endswith('.mp4'):
                mime_type = 'video/mp4'

            if range_header:
                self.serve_range_request(video_path, file_size, range_header, mime_type)
            else:
                self.serve_full_file(video_path, file_size, mime_type)
        except Exception as e:
            print(f"Error serving video {filename}: {e}")

    def serve_range_request(self, video_path, file_size, range_header, mime_type):
        """处理Range请求"""
        try:
            # 兼容各种 Range 格式
            if not range_header.startswith('bytes='):
                self.send_error(400, "Invalid Range header")
                return
            range_value = range_header.replace('bytes=', '').strip()
            if '-' not in range_value:
                self.send_error(400, "Invalid Range header")
                return
            start_str, end_str = range_value.split('-', 1)
            try:
                byte_start = int(start_str) if start_str else 0
            except ValueError:
                byte_start = 0
            try:
                byte_end = int(end_str) if end_str else file_size - 1
            except ValueError:
                byte_end = file_size - 1

            if byte_start > byte_end or byte_end >= file_size:
                self.send_response(416)
                self.send_header('Content-Range', f'bytes */{file_size}')
                self.end_headers()
                return

            content_length = byte_end - byte_start + 1

            self.send_response(206)
            self.send_header('Content-Type', mime_type)
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Content-Range', f'bytes {byte_start}-{byte_end}/{file_size}')
            self.send_header('Content-Length', str(content_length))
            self.end_headers()

            with open(video_path, 'rb') as f:
                f.seek(byte_start)
                remaining = content_length
                while remaining > 0:
                    chunk_size = min(CHUNK_SIZE, remaining)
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
        """提供完整文件"""
        try:
            self.send_response(200)
            self.send_header('Content-Type', mime_type)
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Content-Length', str(file_size))
            self.end_headers()

            with open(video_path, 'rb') as f:
                while True:
                    try:
                        data = f.read(CHUNK_SIZE)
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
        """提供文件下载"""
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
            self.end_headers()

            with open(video_path, 'rb') as f:
                while True:
                    try:
                        data = f.read(CHUNK_SIZE)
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

def get_local_ip():
    """获取本机IP地址"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"

def get_all_ips():
    """获取所有网络接口的IP地址"""
    import socket
    import platform
    
    ips = []
    hostname = socket.gethostname()
    
    try:
        # 获取所有IP地址
        for info in socket.getaddrinfo(hostname, None):
            ip = info[4][0]
            # 过滤IPv4地址,排除本地回环
            if ':' not in ip and ip != '127.0.0.1':
                if ip not in ips:
                    ips.append(ip)
    except Exception:
        pass
    
    # 如果上面的方法失败,尝试另一种方法
    if not ips:
        try:
            import netifaces
            for interface in netifaces.interfaces():
                addresses = netifaces.ifaddresses(interface)
                if netifaces.AF_INET in addresses:
                    for link in addresses[netifaces.AF_INET]:
                        ip = link['addr']
                        if ip != '127.0.0.1' and ip not in ips:
                            ips.append(ip)
        except ImportError:
            # netifaces 未安装,使用默认方法
            default_ip = get_local_ip()
            if default_ip not in ips:
                ips.append(default_ip)
    
    return ips

def main():
    print("=" * 60)
    print("🎬 多硬盘视频服务器")
    print("=" * 60)
    print(f"📁 配置文件: {CONFIG_FILE}")

    available_disks = config.get_available_disks()
    print(f"💾 可用硬盘数量: {len(available_disks)}")
    for disk in available_disks:
        print(f"   {disk['name']}: {disk['path']}")

    if not available_disks:
        print("⚠️  没有可用的视频目录！请检查配置文件")
        return

    port = 8080
    all_ips = get_all_ips()

    print()
    print("🌐 访问地址:")
    print(f"   本地: http://localhost:{port}")
    
    # 显示所有可用的IP地址
    for ip in all_ips:
        # 识别 ZeroTier 网段 (通常是 10.x.x.x 或其他私有网段)
        if ip.startswith('10.'):
            print(f"   ZeroTier: http://{ip}:{port} ⭐")
        else:
            print(f"   局域网: http://{ip}:{port}")
    
    print()
    print("💡 提示:")
    print("   - 如果无法访问,请检查防火墙设置")
    print("   - Windows: 控制面板 > 防火墙 > 允许应用通过防火墙")
    print("   - 确保 Python 或端口 8080 已添加到防火墙例外")
    print("=" * 60)

    try:
        server = ThreadingHTTPServer(('0.0.0.0', port), HighPerformanceVideoHandler)
        print(f"🚀 服务器启动成功，监听端口 {port}")
        print("   按 Ctrl+C 停止服务器")
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 服务器已停止")
    except Exception as e:
        print(f"\n❌ 服务器启动失败: {e}")

if __name__ == '__main__':
    main()
