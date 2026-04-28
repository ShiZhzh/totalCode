import os
import subprocess

# 获取当前目录
current_directory = os.getcwd()

# 遍历当前目录下的文件
for filename in os.listdir(current_directory):
    if filename.endswith('.py') and filename != 'compile.py':
        file_path = os.path.join(current_directory, filename)
        try:
            # 构建 pyinstaller 命令
            command = ['pyinstaller', '--onefile', file_path]
            # 执行命令
            subprocess.run(command, check=True)
            print(f"成功编译 {filename}")
        except subprocess.CalledProcessError as e:
            print(f"编译 {filename} 时出错: {e}")
