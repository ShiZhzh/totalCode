"""
使用方法说明：

1. 启动 server.py 服务端（可用 server.py adduser 用户名 密码 添加用户）。
2. 在两台客户端分别运行 client.py。
3. 按提示输入 Server IP、用户名、密码。
4. 选择发送或接收文件：
   - 发送方输入要发送的文件路径（支持pdf、txt、docx等任意类型，建议放在file目录下）。
   - 接收方会自动在file目录下保存收到的文件，文件名前缀为 recv_。
5. 支持大文件分块传输，所有文件均以二进制方式处理。

注意事项：
- file 目录会自动创建，所有发送和接收的文件都在该目录下。
- 用户信息由服务端管理，保存在 users.json 文件中。
"""

import socket
import threading
import os
import time

CHUNK_SIZE = 4 * 1024 * 1024  # 4MB

def send_file(conn, filepath):
    """
    支持任意类型文件（如pdf, txt, docx等）的二进制传输
    """
    # 确保file目录存在
    file_dir = os.path.join(os.getcwd(), "file")
    if not os.path.exists(file_dir):
        os.makedirs(file_dir)
    filename = os.path.basename(filepath)
    filesize = os.path.getsize(filepath)
    num_chunks = (filesize + CHUNK_SIZE - 1) // CHUNK_SIZE
    # 发送文件名|文件大小|分块大小|分块数，确保完整发送
    header = f"{filename}|{filesize}|{CHUNK_SIZE}|{num_chunks}".encode()
    conn.sendall(header)
    # 等待服务端确认收到header，避免粘包
    ack = conn.recv(2)
    if ack != b"OK":
        print("服务端未准备好接收文件")
        return
    with open(filepath, "rb") as f:
        for i in range(num_chunks):
            chunk = f.read(CHUNK_SIZE)
            conn.sendall(chunk)
    print("文件发送完成")

def recv_file(conn):
    """
    支持任意类型文件（如pdf, txt, docx等）的二进制接收
    """
    # 确保file目录存在
    file_dir = os.path.join(os.getcwd(), "file")
    if not os.path.exists(file_dir):
        os.makedirs(file_dir)
    info = conn.recv(1024).decode()
    filename, filesize, chunk_size, num_chunks = info.split("|")
    filesize = int(filesize)
    chunk_size = int(chunk_size)
    num_chunks = int(num_chunks)
    # 发送确认，避免header和数据粘包
    conn.sendall(b"OK")
    out_path = os.path.join(file_dir, "recv_" + filename)
    with open(out_path, "wb") as f:
        received = 0
        for i in range(num_chunks):
            to_read = min(chunk_size, filesize - received)
            chunk = b''
            while len(chunk) < to_read:
                data = conn.recv(to_read - len(chunk))
                if not data:
                    break
                chunk += data
            f.write(chunk)
            received += len(chunk)
    print(f"文件接收完成，保存在: {out_path}")

def recv_offline_file(s):
    """
    接收离线文件，保存到 rev_file 目录
    """
    rev_dir = os.path.join(os.getcwd(), "rev_file")
    if not os.path.exists(rev_dir):
        os.makedirs(rev_dir)
    info = s.recv(1024).decode()
    # 修正：如果没有离线文件，info 为空或不是4段
    if not info or info.count("|") != 3:
        print("没有待接收的离线文件。")
        return
    filename, filesize, chunk_size, num_chunks = info.split("|")
    filesize = int(filesize)
    chunk_size = int(chunk_size)
    num_chunks = int(num_chunks)
    s.sendall(b"OK")
    out_path = os.path.join(rev_dir, filename)
    with open(out_path, "wb") as f:
        received = 0
        for i in range(num_chunks):
            to_read = min(chunk_size, filesize - received)
            chunk = b''
            while len(chunk) < to_read:
                data = s.recv(to_read - len(chunk))
                if not data:
                    break
                chunk += data
            f.write(chunk)
            received += len(chunk)
    print(f"离线文件接收完成，保存在: {out_path}")

def main():
    while True:
        server_ip = input("输入Server IP (输入 exit 退出): ")
        if server_ip.strip().lower() == "exit":
            print("已退出。")
            break
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((server_ip, 9000))
        except Exception as e:
            print(f"连接服务器失败: {e}")
            continue
        username = input("用户名 (输入 exit 退出): ")
        if username.strip().lower() == "exit":
            print("已退出。")
            s.close()
            break
        password = input("密码: ")
        target = input("请输入要发送/接收的对象用户名: ")
        s.send(username.encode())
        s.send(password.encode())
        s.send(target.encode())
        result = s.recv(1024)
        if result != b"OK":
            print("验证失败或无好友关系")
            s.close()
            continue

        # 新增：上线后自动检查是否有未查收的离线文件
        s.sendall(b"RECEIVE_OFFLINE")
        print("正在检查是否有未查收的离线文件...")
        recv_offline_file(s)

        # 修正：如果没有离线文件，主动发送一个空行，防止阻塞
        s.settimeout(2)
        try:
            peer_info = s.recv(1024).decode()
        except socket.timeout:
            print("服务器无响应，已断开。")
            s.close()
            continue
        s.settimeout(None)
        # 修正：如果peer_info不是ip:port格式，跳过后续直连逻辑
        if peer_info == "WAIT_TARGET_ONLINE":
            print("目标用户未上线，进入离线文件传输（由服务端暂存）...")
            file_dir = os.path.join(os.getcwd(), "file")
            if not os.path.exists(file_dir):
                os.makedirs(file_dir)
            file_path = input("输入要发送的文件路径 (输入 exit 退出): ")
            if file_path.strip().lower() == "exit":
                print("已退出。")
                s.close()
                break
            if not os.path.isabs(file_path):
                file_path = os.path.join(file_dir, file_path)
            send_file(s, file_path)
            print("文件已上传至服务端，等待目标用户上线自动推送。")
            print("如需退出请按 Ctrl+C 或输入 exit。等待推送结果中...")
            try:
                while True:
                    cmd = input("输入 receive_offline 接收离线文件，exit 退出，或回车继续等待：").strip().lower()
                    if cmd == "exit":
                        print("已退出。")
                        break
                    elif cmd == "receive_offline":
                        s.sendall(b"RECEIVE_OFFLINE")
                        recv_offline_file(s)
                    else:
                        # 非阻塞检查服务器消息
                        s.settimeout(0.5)
                        try:
                            msg = s.recv(1024)
                            if not msg:
                                print("与服务器连接已关闭。")
                                break
                            print(f"服务器消息: {msg.decode(errors='ignore')}")
                        except socket.timeout:
                            pass
                        s.settimeout(None)
            except KeyboardInterrupt:
                print("\n用户主动退出。")
            except Exception as e:
                print(f"连接异常: {e}")
            s.close()
            continue
        elif ":" not in peer_info:
            print(f"服务器消息: {peer_info}")
            s.close()
            continue
        else:
            peer_ip, peer_port = peer_info.split(":")
            peer_port = int(peer_port)
            print(f"对方信息: {peer_ip}:{peer_port}")

            choice = input("发送文件请输入1，接收文件请输入2 (输入 exit 退出): ")
            if choice.strip().lower() == "exit":
                print("已退出。")
                s.close()
                break
            if choice == "1":
                peer_conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                peer_conn.connect((peer_ip, peer_port))
                file_dir = os.path.join(os.getcwd(), "file")
                if not os.path.exists(file_dir):
                    os.makedirs(file_dir)
                file_path = input("输入要发送的文件路径 (输入 exit 退出): ")
                if file_path.strip().lower() == "exit":
                    print("已退出。")
                    peer_conn.close()
                    s.close()
                    break
                if not os.path.isabs(file_path):
                    file_path = os.path.join(file_dir, file_path)
                send_file(peer_conn, file_path)
                peer_conn.close()
            else:
                listen_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                listen_sock.bind(('', peer_port))
                listen_sock.listen(1)
                conn, _ = listen_sock.accept()
                recv_file(conn)
                conn.close()
            s.close()

if __name__ == "__main__":
    main()
