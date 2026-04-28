# 非阻塞模块
import socketserver
import socket

# 自定义IPv6多线程TCP服务器
class ThreadingTCPServerV6(socketserver.ThreadingTCPServer):
    address_family = socket.AF_INET6

# 首先我们需要定义一个类
class my_socket_server(socketserver.BaseRequestHandler):
    def setup(self):
        pass

    def handle(self):
        conn = self.request
        print("连接成功")
        msg = "Hello World!"
        conn.send(msg.encode())
        while True:
            data = conn.recv(1024)
            print(data.decode())
            if data == b'exit':
                break
            conn.send(data)
        conn.close()

    def finish(self):
        pass

if __name__ == "__main__":
    print("正在等待接收数据。。。。。。")
    # 创建IPv6多线程实例，监听所有IPv6地址
    server = ThreadingTCPServerV6(('::', 8888, 0, 0), my_socket_server)
    server.serve_forever()