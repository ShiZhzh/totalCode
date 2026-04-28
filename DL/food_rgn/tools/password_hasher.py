"""
密码哈希工具 - 用于从明文密码生成SHA256哈希值
"""
import hashlib
import sys
import os

# 添加父目录到路径以便导入项目模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.common import hash_password


def hash_password_local(password):
    """使用SHA256加密密码"""
    return hashlib.sha256(password.encode('utf-8')).hexdigest()


def main():
    """主函数 - 交互式密码哈希工具"""
    print("=" * 60)
    print("🔐 密码哈希工具 (SHA256)")
    print("=" * 60)
    
    while True:
        print("\n请选择操作:")
        print("1. 单个密码哈希")
        print("2. 批量密码哈希")
        print("3. 验证密码哈希")
        print("0. 退出")
        
        choice = input("\n请输入选项 (0-3): ").strip()
        
        if choice == '0':
            print("\n👋 再见!")
            break
            
        elif choice == '1':
            password = input("\n请输入明文密码: ").strip()
            if password:
                hashed = hash_password_local(password)
                print(f"\n✅ 明文密码: {password}")
                print(f"✅ 哈希密钥: {hashed}")
                print(f"✅ 长度: {len(hashed)} 字符")
            else:
                print("❌ 密码不能为空")
                
        elif choice == '2':
            print("\n请输入多个密码 (每行一个,输入空行结束):")
            passwords = []
            while True:
                pwd = input().strip()
                if not pwd:
                    break
                passwords.append(pwd)
            
            if passwords:
                print(f"\n✅ 共 {len(passwords)} 个密码的哈希结果:\n")
                for i, pwd in enumerate(passwords, 1):
                    hashed = hash_password_local(pwd)
                    print(f"{i}. 明文: {pwd}")
                    print(f"   哈希: {hashed}\n")
            else:
                print("❌ 未输入任何密码")
                
        elif choice == '3':
            password = input("\n请输入明文密码: ").strip()
            expected_hash = input("请输入预期的哈希值: ").strip()
            
            if password and expected_hash:
                actual_hash = hash_password_local(password)
                if actual_hash == expected_hash:
                    print("\n✅ 验证成功! 密码哈希匹配")
                else:
                    print("\n❌ 验证失败! 密码哈希不匹配")
                    print(f"预期: {expected_hash}")
                    print(f"实际: {actual_hash}")
            else:
                print("❌ 密码和哈希值不能为空")
                
        else:
            print("❌ 无效选项,请重新选择")


if __name__ == '__main__':
    # 快速示例
    print("\n📝 快速示例:")
    examples = [
        "123456",
        "password",
        "admin123",
        "shizhizhuo5615"
    ]
    
    for pwd in examples:
        hashed = hash_password_local(pwd)
        print(f"密码: {pwd:20s} -> 哈希: {hashed}")
    
    print("\n" + "=" * 60)
    
    # 启动交互模式
    main()
