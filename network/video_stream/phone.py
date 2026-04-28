import json
import mimetypes
import os
import socket
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn

# 配置文件路径 (与 run.py 共享配置)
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
        "default_disk": "default"
    }
}

class ApiServerConfig:
    def __init__(self):
        self.config = self.load_config()
        self.disks = {disk['id']: disk for disk in self.config['video_disks']}
        self.chunk_size = self.config.get('settings', {}).get('chunk_size', 262144)

    def load_config(self):
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                return config
            else:
                return DEFAULT_CONFIG
        except Exception as e:
            print(f"Error loading config: {e}")
            return DEFAULT_CONFIG

    def get_disk_path(self, disk_id):
        return self.disks.get(disk_id, {}).get('path', '')

    def get_available_disks(self):
        available = []
        for disk in self.config['video_disks']:
            if os.path.exists(disk['path']):
                available.append(disk)
        return available

config = ApiServerConfig()
CHUNK_SIZE = config.chunk_size

class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True

class MobileVideoHandler(BaseHTTPRequestHandler):
    timeout = 60

    def log_message(self, format, *args):
        # 简化日志，只打印请求行
        print(f"[{self.address_string()}] {format % args}")

    def send_json(self, data):
        """辅助方法：发送JSON响应"""
        response = json.dumps(data, ensure_ascii=False)
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*') # 允许跨域
        self.send_header('Content-Length', str(len(response.encode('utf-8'))))
        self.end_headers()
        self.wfile.write(response.encode('utf-8'))

    def do_GET(self):
        try:
            parsed_path = urllib.parse.urlparse(self.path)
            path = parsed_path.path
            query = urllib.parse.parse_qs(parsed_path.query)

            if path == '/':
                self.send_json({"status": "running", "service": "Video API Server", "version": "1.0"})
            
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
            
            else:
                self.send_error(404, "API endpoint not found")
                
        except Exception as e:
            print(f"Request error: {e}")
            self.send_error(500, str(e))

    def serve_disks_api(self):
        disks = config.get_available_disks()
        self.send_json({"disks": disks})

    def serve_content_api(self, disk_id, folder_path):
        disk_path = config.get_disk_path(disk_id)
        if not disk_path or not os.path.exists(disk_path):
            self.send_json({"folders": [], "videos": [], "error": "Disk not found"})
            return

        full_path = os.path.join(disk_path, folder_path) if folder_path else disk_path
        if not os.path.exists(full_path):
            self.send_json({"folders": [], "videos": [], "error": "Path not found"})
            return

        video_extensions = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v'}
        folders = []
        videos = []

        try:
            for item in os.listdir(full_path):
                item_path = os.path.join(full_path, item)
                relative_path = os.path.join(folder_path, item).replace('\\', '/') if folder_path else item

                if os.path.isdir(item_path):
                    folders.append({
                        "name": item,
                        "path": relative_path,
                        "type": "folder"
                    })
                elif os.path.isfile(item_path):
                    ext = os.path.splitext(item)[1].lower()
                    if ext in video_extensions and os.path.getsize(item_path) > 0:
                        videos.append({
                            "name": item,
                            "path": relative_path,
                            "type": "video"
                        })
        except Exception as e:
            print(f"Scan error: {e}")

        # 简单的排序
        folders.sort(key=lambda x: x['name'].lower())
        videos.sort(key=lambda x: x['name'].lower())
        
        self.send_json({"folders": folders, "videos": videos})

    def serve_video(self, disk_id, filename):
        """流式传输视频，支持 Range 头"""
        disk_path = config.get_disk_path(disk_id)
        filename = filename.replace('..', '').replace('\\', '/').lstrip('/')
        video_path = os.path.join(disk_path, filename)

        if not os.path.exists(video_path):
            self.send_error(404, "Video file not found")
            return

        try:
            file_size = os.path.getsize(video_path)
            range_header = self.headers.get('Range')
            # 强制 MP4 MIME 类型以确保兼容性
            mime_type = 'video/mp4' if video_path.lower().endswith('.mp4') else mimetypes.guess_type(video_path)[0] or 'application/octet-stream'

            if range_header:
                self.serve_range_request(video_path, file_size, range_header, mime_type)
            else:
                self.serve_full_file(video_path, file_size, mime_type)
        except Exception as e:
            print(f"Streaming error: {e}")

    def serve_range_request(self, video_path, file_size, range_header, mime_type):
        try:
            range_value = range_header.replace('bytes=', '').strip()
            start_str, end_str = range_value.split('-', 1) if '-' in range_value else (range_value, '')
            
            byte_start = int(start_str) if start_str else 0
            byte_end = int(end_str) if end_str else file_size - 1
            
            if byte_start > byte_end:
                self.send_error(416, "Range Not Satisfiable")
                return

            content_length = byte_end - byte_start + 1
            
            self.send_response(206)
            self.send_header('Content-Type', mime_type)
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Content-Range', f'bytes {byte_start}-{byte_end}/{file_size}')
            self.send_header('Content-Length', str(content_length))
            self.send_header('Access-Control-Allow-Origin', '*') 
            self.end_headers()

            with open(video_path, 'rb') as f:
                f.seek(byte_start)
                remaining = content_length
                while remaining > 0:
                    chunk = f.read(min(CHUNK_SIZE, remaining))
                    if not chunk: break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except Exception:
            pass # 客户端断开连接是正常的

    def serve_full_file(self, video_path, file_size, mime_type):
        try:
            self.send_response(200)
            self.send_header('Content-Type', mime_type)
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Content-Length', str(file_size))
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            with open(video_path, 'rb') as f:
                while True:
                    chunk = f.read(CHUNK_SIZE)
                    if not chunk: break
                    self.wfile.write(chunk)
        except Exception:
            pass

def get_local_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"

def main():
    port = 8080
    ip = get_local_ip()
    print(f"📱 视频API服务器启动: http://{ip}:{port}")
    print(f"   API 接口: /api/disks, /api/content, /video/...")
    
    server = ThreadingHTTPServer(('0.0.0.0', port), MobileVideoHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass

if __name__ == '__main__':
    main()
