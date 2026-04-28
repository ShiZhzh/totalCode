from flask import Flask, render_template, request, redirect, session, url_for, jsonify
import socket
import json
import os
import psutil

app = Flask(__name__, template_folder='templates')
app.secret_key = 'your_secret_key'  # 用于session

USERS_FILE = 'users.json'
CONTACTS_FILE = 'contacts.json'
MESSAGES_FILE = 'messages.json'

def load_json(filename, default):
    if not os.path.exists(filename):
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(default, f)
    with open(filename, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_json(filename, data):
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_users():
    return load_json(USERS_FILE, {"admin": "admin"})

def get_contacts():
    return load_json(CONTACTS_FILE, {})

def get_messages():
    return load_json(MESSAGES_FILE, [])

def save_users(users):
    save_json(USERS_FILE, users)

def save_contacts(contacts):
    save_json(CONTACTS_FILE, contacts)

def save_messages(messages):
    save_json(MESSAGES_FILE, messages)

@app.route('/', methods=['GET'])
def index():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('test.html', username=session['username'])

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        users = get_users()
        if username in users and users[username] == password:
            session['username'] = username
            return redirect(url_for('index'))
        return render_template('login.html', error='用户名或密码错误')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        users = get_users()
        if username in users:
            return render_template('register.html', error='用户名已存在')
        users[username] = password
        save_users(users)
        # 初始化联系人
        contacts = get_contacts()
        contacts[username] = []
        save_contacts(contacts)
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('login'))

@app.route('/contacts', methods=['GET', 'POST'])
def contacts():
    if 'username' not in session:
        return redirect(url_for('login'))
    username = session['username']
    contacts = get_contacts()
    if request.method == 'POST':
        contact = request.form.get('contact')
        if contact and contact not in contacts.get(username, []):
            contacts.setdefault(username, []).append(contact)
            save_contacts(contacts)
    return render_template('contacts.html', contacts=contacts.get(username, []))

@app.route('/chat/<contact>', methods=['GET', 'POST'])
def chat(contact):
    if 'username' not in session:
        return redirect(url_for('login'))
    username = session['username']
    messages = get_messages()
    if request.method == 'POST':
        msg = request.form.get('msg')
        if msg:
            messages.append({
                "from": username,
                "to": contact,
                "msg": msg
            })
            save_messages(messages)
    # 只显示与该联系人的聊天
    chat_msgs = [m for m in messages if (m['from'] == username and m['to'] == contact) or (m['from'] == contact and m['to'] == username)]
    return render_template('chat.html', contact=contact, messages=chat_msgs)

@app.route('/admin/messages')
def admin_messages():
    if 'username' not in session or session['username'] != 'admin':
        return "无权限", 403
    messages = get_messages()
    return render_template('admin_messages.html', messages=messages)

def get_ipv6_addresses():
    # 获取本机所有IPv6地址（不包括回环和本地链路）
    ipv6_addrs = []
    for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET6):
        addr = info[4][0]
        # 排除回环和本地链路地址
        if not (addr.startswith('fe80') or addr == '::1'):
            ipv6_addrs.append(addr)
    return ipv6_addrs

def get_zerotier_ipv4():
    for iface, addrs in psutil.net_if_addrs().items():
        if "ZeroTier" in iface:
            for addr in addrs:
                if addr.family == socket.AF_INET:
                    return addr.address
    return None

if __name__ == '__main__':
    # 检测并打印所有可用IPv6地址
    ipv6_addrs = get_ipv6_addresses()
    zerotier_ipv4 = get_zerotier_ipv4()

    if not ipv6_addrs:
        print("未检测到全局IPv6地址，仅可通过本地或 ZeroTier IPv4 地址访问：")
        if zerotier_ipv4:
            print(f"  http://{zerotier_ipv4}:8080/")
        else:
            print("未检测到 ZeroTier IPv4 地址")
    else:
        print("可通过以下IPv6地址访问：")
        for addr in ipv6_addrs:
            print(f"  http://[{addr}]:8080/")
        print(f"也可通过 ZeroTier IPv4 地址访问：")
        if zerotier_ipv4:
            print(f"  http://{zerotier_ipv4}:8080/")
        else:
            print("未检测到 ZeroTier IPv4 地址")
            app.run(host=zerotier_ipv4, port=8080, debug=True)