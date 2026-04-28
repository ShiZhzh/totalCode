"""
快速密码哈希计算器
用法: python quick_hash.py <明文密码>
"""
import hashlib
import sys


def hash_password(password):
    """SHA256哈希"""
    return hashlib.sha256(password.encode('utf-8')).hexdigest()


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("用法: python quick_hash.py <明文密码>")
        print("\n示例:")
        print("  python quick_hash.py 123456")
        print("  python quick_hash.py mypassword")
        sys.exit(1)
    
    password = sys.argv[1]
    hashed = hash_password(password)
    
    print(f"明文密码: {password}")
    print(f"SHA256哈希: {hashed}")
