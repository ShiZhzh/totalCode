import numpy as np
import matplotlib.pyplot as plt

# 1. 原始数据（排除用户ID，按维度顺序：月消费频次、单次平均消费额、商品品类数、会员等级、退货率）
data = np.array([
    [12, 450, 8, 5, 1.2],   # U1
    [5, 180, 3, 2, 5.8],    # U2
    [9, 320, 6, 4, 2.5],    # U3
    [3, 90, 2, 1, 8.3],     # U4
    [10, 380, 7, 5, 1.8],   # U5
    [7, 250, 4, 3, 3.1],    # U6
    [11, 420, 9, 5, 0.9],   # U7
    [6, 210, 3, 2, 4.7],    # U8
    [8, 290, 5, 3, 2.9],    # U9
    [2, 120, 1, 1, 9.5]     # U10
])

# 2. 最小-最大归一化
def minmax_normalize(data):
    min_vals = np.min(data, axis=0)
    max_vals = np.max(data, axis=0)
    return (data - min_vals) / (max_vals - min_vals + 1e-8)  # 避免除零

normalized_data = minmax_normalize(data)

# 3. 定义平行坐标系参数
dimensions = ["1", "2", "3", "4", "5"]
n_dims = len(dimensions)
user_labels = [f"U{i+1}" for i in range(len(data))]

# 4. 绘制平行坐标系
plt.figure(figsize=(12, 6))
# 绘制平行轴线
for i in range(n_dims):
    plt.axvline(x=i, color='gray', alpha=0.5, linestyle='-')

# 定义用户类型（高价值用户：U1、U3、U5、U7；异常用户：U4、U10）
high_value_users = [0, 2, 4, 6]  # U1、U3、U5、U7的索引
abnormal_users = [3, 9]          # U4、U10的索引
normal_users = [1, 5, 7, 8]      # 其余用户

# 绘制不同类型用户的轨迹
for idx in range(len(normalized_data)):
    x = np.arange(n_dims)
    y = normalized_data[idx]
    if idx in high_value_users:
        plt.plot(x, y, color='red', linewidth=2, label='高价值用户' if idx == 0 else "")
    elif idx in abnormal_users:
        plt.plot(x, y, color='orange', linewidth=1.5, linestyle='--', label='异常用户' if idx == 3 else "")
    else:
        plt.plot(x, y, color='black', linewidth=1, alpha=0.6, label='普通用户' if idx == 1 else "")
    # 添加用户ID标签（在最后一条轴右侧）
    plt.text(n_dims - 0.1, y[-1], user_labels[idx], fontsize=8, va='center')

# 5. 设置图表样式
plt.xticks(np.arange(n_dims), dimensions, fontsize=10)
plt.yticks([])  # 隐藏y轴（归一化值无需显示，重点看相对位置）
plt.title('parallel', fontsize=14, pad=20)
plt.legend(loc='upper right', fontsize=8)
plt.grid(axis='y', alpha=0.3)
plt.tight_layout()
plt.show()