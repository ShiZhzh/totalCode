import socket

# 创建IPv6的TCP客户端socket
client = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
# 访问服务器的IPv6地址和端口
ip_port = ('::1', 8888, 0, 0)  # ::1 是本地IPv6回环地址，实际通信请替换为服务器IPv6地址
# 连接主机
client.connect(ip_port)
# 定义发送循环信息
while True:
    # 接收主机信息 每次接收缓冲区1024个字节
    data = client.recv(1024)
    # 打印接收数据
    print(data.decode())
    msg_input = input("请输入发送的消息：")
    if msg_input == 'exit':
        break
    client.send(msg_input.encode())