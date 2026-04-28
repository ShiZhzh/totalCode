import socket
import threading
import json
import os

USERS_FILE = os.path.join(os.path.dirname(__file__), "users.json")
SEV_FILE_DIR = os.path.join(os.path.dirname(__file__), "sev_file")
if not os.path.exists(SEV_FILE_DIR):
    os.makedirs(SEV_FILE_DIR)
online_users = {}  # username: (conn, addr, target)
pending_files = {}  # (from_user, to_user): [filepath, fileinfo]

def load_users():
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, "w") as f:
            json.dump({}, f)
    with open(USERS_FILE, "r") as f:
        return json.load(f)

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)

def add_user(username, password):
    users = load_users()
    if username not in users:
        users[username] = {"password": password, "friends": []}
        save_users(users)
        print(f"用户 {username} 添加成功")
    else:
        print(f"用户 {username} 已存在")

def del_user(username):
    users = load_users()
    if username in users:
        del users[username]
        # 同时从其他用户的friends中移除
        for u in users:
            if username in users[u].get("friends", []):
                users[u]["friends"].remove(username)
        save_users(users)
        print(f"用户 {username} 删除成功")
    else:
        print(f"用户 {username} 不存在")

def add_friend(username, friend):
    users = load_users()
    if username in users and friend in users:
        if friend not in users[username]["friends"]:
            users[username]["friends"].append(friend)
            save_users(users)
            print(f"{username} 已添加 {friend} 为好友")
        else:
            print(f"{friend} 已经是 {username} 的好友")
    else:
        print("用户不存在")

def del_friend(username, friend):
    users = load_users()
    if username in users and friend in users[username]["friends"]:
        users[username]["friends"].remove(friend)
        save_users(users)
        print(f"{username} 已移除 {friend} 好友")
    else:
        print("好友关系不存在")

def print_local_ips():
    print("可用Server IP地址：")
    hostname = socket.gethostname()
    try:
        for ip in socket.gethostbyname_ex(hostname)[2]:
            if not ip.startswith("127."):
                print(f"  {ip}")
    except Exception:
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        print(f"  {s.getsockname()[0]}")
        s.close()
    except Exception:
        pass

def handle_file_transfer(from_user, to_user, conn):
    print(f"[INFO] {from_user} 向 {to_user} 离线发送文件，准备接收文件头...")
    info = b""
    # 优化header接收，避免阻塞：每次recv后尝试decode并split
    while True:
        part = conn.recv(1024)
        if not part:
            print("[ERROR] 客户端断开连接，未收到完整文件头")
            return
        info += part
        try:
            decoded = info.decode()
            if decoded.count("|") >= 3:
                break
        except UnicodeDecodeError:
            continue
    info = info.decode()
    filename, filesize, chunk_size, num_chunks = info.split("|")
    filesize = int(filesize)
    chunk_size = int(chunk_size)
    num_chunks = int(num_chunks)
    print(f"[INFO] 文件头接收完成: {filename}, 大小: {filesize}, 分块: {num_chunks}")
    conn.sendall(b"OK")
    temp_path = os.path.join(SEV_FILE_DIR, f"{from_user}_to_{to_user}_{filename}")
    with open(temp_path, "wb") as f:
        received = 0
        for i in range(num_chunks):
            to_read = min(chunk_size, filesize - received)
            chunk = b''
            while len(chunk) < to_read:
                data = conn.recv(to_read - len(chunk))
                if not data:
                    print(f"[ERROR] 客户端断开连接，文件未完整接收")
                    return
                chunk += data
            f.write(chunk)
            received += len(chunk)
            print(f"[INFO] 已接收分块 {i+1}/{num_chunks}，累计 {received}/{filesize} 字节")
    pending_files[(from_user, to_user)] = [temp_path, info]
    print(f"[INFO] 文件已暂存: {temp_path}")

def send_pending_file(to_user, from_user, peer_conn):
    key = (from_user, to_user)
    if key in pending_files:
        temp_path, info = pending_files[key]
        print(f"[INFO] 检测到待发送文件 {temp_path}，正在推送给 {to_user} ...")
        peer_conn.send(info.encode())
        with open(temp_path, "rb") as f:
            while True:
                data = f.read(4 * 1024 * 1024)
                if not data:
                    break
                peer_conn.sendall(data)
        print(f"[INFO] 已将文件 {temp_path} 发送给 {to_user}")
        os.remove(temp_path)
        del pending_files[key]

def handle_client(conn, addr):
    print(f"[INFO] 新连接: {addr}")
    try:
        username = conn.recv(1024).decode()
        password = conn.recv(1024).decode()
        target = conn.recv(1024).decode()
        print(f"[INFO] 用户登录: {username}，目标: {target}")
        users = load_users()
        if (
            username in users and
            users[username]["password"] == password and
            target in users and
            target in users[username].get("friends", [])
        ):
            print(f"[INFO] 用户 {username} 验证通过")
            conn.send(b"OK")
            online_users[username] = (conn, addr, target)
            import time
            start_time = time.time()
            notified = False
            while True:
                # 修正：只有收到数据时才处理RECEIVE_OFFLINE，否则不阻塞
                try:
                    conn.settimeout(0.5)
                    try:
                        cmd = conn.recv(1024, socket.MSG_PEEK)
                        if cmd:
                            cmd = conn.recv(1024)
                            if cmd == b"RECEIVE_OFFLINE":
                                # 离线文件支持多文件，扫描sev_file目录
                                found = False
                                for fname in os.listdir(SEV_FILE_DIR):
                                    # 匹配 from_user_to_user_ 前缀
                                    prefix = f"{target}_to_{username}_"
                                    if fname.startswith(prefix):
                                        temp_path = os.path.join(SEV_FILE_DIR, fname)
                                        with open(temp_path, "rb") as f:
                                            info = None
                                            # 查找pending_files中的info
                                            for k, v in pending_files.items():
                                                if v[0] == temp_path:
                                                    info = v[1]
                                                    break
                                            if not info:
                                                # 兼容异常情况，尝试从文件名解析
                                                info = fname[len(prefix):] + "|0|0|0"
                                            print(f"[INFO] {username} 请求接收离线文件 {temp_path}")
                                            conn.send(info.encode())
                                            # 等待客户端OK
                                            ack = conn.recv(2)
                                            if ack == b"OK":
                                                f.seek(0)
                                                while True:
                                                    data = f.read(4 * 1024 * 1024)
                                                    if not data:
                                                        break
                                                    conn.sendall(data)
                                            print(f"[INFO] 已将离线文件 {temp_path} 发送给 {username}")
                                        os.remove(temp_path)
                                        # 从pending_files中移除
                                        for k in list(pending_files.keys()):
                                            if pending_files[k][0] == temp_path:
                                                del pending_files[k]
                                        found = True
                                        break
                                if not found:
                                    conn.send(b"")
                                continue
                    except socket.timeout:
                        pass
                    conn.settimeout(None)
                except Exception:
                    break
                if (
                    target in online_users and
                    online_users[target][2] == username
                ):
                    print(f"[INFO] {username} 和 {target} 均已在线，准备直连")
                    break
                if time.time() - start_time > 5:
                    print(f"[INFO] 目标用户 {target} 未上线，进入离线暂存流程")
                    handle_file_transfer(username, target, conn)
                    return
                if not notified:
                    try:
                        conn.send(b"WAIT_TARGET_ONLINE")
                        notified = True
                        print(f"[INFO] 通知 {username} 等待目标用户上线")
                    except Exception:
                        break
                time.sleep(1)
            peer_addr = online_users[target][1]
            conn.send(f"{peer_addr[0]}:{peer_addr[1]}".encode())
            send_pending_file(username, target, conn)
        else:
            print(f"[WARN] 用户 {username} 验证失败或无好友关系")
            conn.send(b"FAIL")
            conn.close()
    except Exception as e:
        print(f"[ERROR] 处理客户端 {addr} 时出错: {e}")
        conn.close()

def server_main():
    print_local_ips()
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(('0.0.0.0', 9000))
    s.listen(10)
    print("Server listening on port 9000...")
    while True:
        conn, addr = s.accept()
        threading.Thread(target=handle_client, args=(conn, addr)).start()

def main():
    import sys
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "adduser" and len(sys.argv) == 4:
            add_user(sys.argv[2], sys.argv[3])
        elif cmd == "deluser" and len(sys.argv) == 3:
            del_user(sys.argv[2])
        elif cmd == "addfriend" and len(sys.argv) == 4:
            add_friend(sys.argv[2], sys.argv[3])
        elif cmd == "delfriend" and len(sys.argv) == 4:
            del_friend(sys.argv[2], sys.argv[3])
        else:
            print("用法:")
            print("  python server.py                   # 启动服务")
            print("  python server.py adduser 用户名 密码")
            print("  python server.py deluser 用户名")
            print("  python server.py addfriend 用户名 好友名")
            print("  python server.py delfriend 用户名 好友名")
    else:
        server_main()

if __name__ == "__main__":
    main()
