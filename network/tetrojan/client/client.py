import os
import json
import base64
import time
import requests
import websocket
import threading
import subprocess

SERVER_URL = "http://127.0.0.1:8080"
WS_URL = "ws://127.0.0.1:8080/api/client/ws"

client_id = None
client_hash = None
cmd_output = ""

def register_client():
    global client_id, client_hash
    response = requests.get(f"{SERVER_URL}/api/client/reg")
    if response.status_code == 200:
        data = response.json()
        client_id = data["client_id"]
        client_hash = data["hash"]
        print(f"Registered with client_id: {client_id}")
    else:
        print("Failed to register client.")
        exit(1)

def handle_commands(commands):
    global cmd_output
    for command in commands:
        if command["name"] == "cmd":
            result = subprocess.run(command["value"], shell=True, capture_output=True, text=True)
            cmd_output += result.stdout + result.stderr
            update_cmd_page()
        elif command["name"] == "screenshot":
            take_screenshot()
        elif command["name"] == "restart_cmd":
            cmd_output = ""
        elif command["name"] == "refresh_cmd":
            update_cmd_page()
        elif command["name"] == "download_file":
            download_file(command["value"])
        elif command["name"] == "upload_file":
            upload_file(command["value"])

def update_cmd_page():
    global cmd_output
    requests.post(f"{SERVER_URL}/api/client/cmd_page_update", json={
        "client_id": client_id,
        "cmd_page": cmd_output
    })

def take_screenshot():
    try:
        import pyautogui
        screenshot = pyautogui.screenshot()
        screenshot_path = os.path.join(os.getcwd(), "screenshot.png")
        print(f"Saving screenshot to {screenshot_path}")  # 添加日志
        screenshot.save(screenshot_path)
        with open(screenshot_path, "rb") as f:
            screenshot_b64 = base64.b64encode(f.read()).decode()
        response = requests.post(f"{SERVER_URL}/api/client/screenshot", json={
            "client_id": client_id,
            "screenshot": screenshot_b64
        })
        print(f"Screenshot upload response: {response.status_code}, {response.text}")  # 添加日志
        # os.remove(screenshot_path)
        print(f"Screenshot saved locally at {screenshot_path}")
    except ImportError:
        print("pyautogui is not installed. Please install it to enable screenshot functionality.")
    except Exception as e:
        print(f"Error taking screenshot: {e}")

def download_file(command):
    task_key = command["task_key"]
    filename = command["filename"]
    url = f"{SERVER_URL}/api/client/file_download?task_key={task_key}"

    try:
        response = requests.get(url, stream=True)
        response.raise_for_status()
        file_path = os.path.join(os.getcwd(), filename)
        with open(file_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        print(f"File downloaded: {file_path}")

        # 上报成功结果
        requests.post(f"{SERVER_URL}/api/client/file_transfer_result", json={
            "task_key": task_key,
            "status": "success"
        })
    except Exception as e:
        print(f"Error downloading file: {e}")
        # 上报失败结果
        requests.post(f"{SERVER_URL}/api/client/file_transfer_result", json={
            "task_key": task_key,
            "status": "failed",
            "error": str(e)
        })

def upload_file(command):
    task_key = command["task_key"]
    filename = command["filename"]
    download_url = command["download_url"]

    try:
        file_path = os.path.join(os.getcwd(), filename)
        with open(file_path, "rb") as f:
            files = {"file": (filename, f)}
            response = requests.post(f"{SERVER_URL}/api/client/file_upload", data={"task_key": task_key}, files=files)
        response.raise_for_status()
        print(f"File uploaded: {file_path}")
    except Exception as e:
        print(f"Error uploading file: {e}")

def websocket_thread():
    ws = websocket.WebSocketApp(f"{WS_URL}?client_id={client_id}&hash={client_hash}",
                                on_message=lambda ws, msg: handle_commands(json.loads(msg)["commands"]),
                                on_close=lambda ws, close_status_code, close_msg: print("WebSocket closed."))
    while True:
        try:
            ws.run_forever()
        except Exception as e:
            print(f"WebSocket error: {e}")
        time.sleep(5)

if __name__ == "__main__":
    register_client()
    threading.Thread(target=websocket_thread, daemon=True).start()
    while True:
        time.sleep(1)
