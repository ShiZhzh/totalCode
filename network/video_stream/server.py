import socket
import threading
from http.server import HTTPServer
from socketserver import ThreadingMixIn

from config import config, CONFIG_FILE
from handler import HighPerformanceVideoHandler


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
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 33554432)  # 32MB
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 33554432)  # 32MB
    
    def process_request_thread(self, request, client_address):
        """重写线程处理方法以支持更好的并发控制"""
        with self._thread_lock:
            self._thread_count += 1
        try:
            super().process_request_thread(request, client_address)
        finally:
            with self._thread_lock:
                self._thread_count -= 1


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
    print(f"💾 默认块大小: {config.chunk_size // (1024*1024)}MB")
    print(f"🚀 最大块大小: {config.config['settings']['max_chunk_size'] // (1024*1024*1024)}GB")
    print(f"📦 读取缓冲区: {config.config['settings']['read_buffer_size'] // (1024*1024)}MB")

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
