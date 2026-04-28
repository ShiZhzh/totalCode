import pickle
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sys

# 补丁：兼容旧的 pandas.indexes
import pandas.core.indexes as new_indexes
sys.modules['pandas.indexes'] = new_indexes

# 读取 LSWMD.pkl
with open("LSWMD.pkl", "rb") as f:
    data = pickle.load(f, encoding="latin1")

print("数据类型:", type(data))
print("DataFrame 大小:", data.shape)
print("列名:", data.columns)

# 假设 wafer 图像存储在 "waferMap" 这一列
col_name = "waferMap"

n_show = 5
plt.figure(figsize=(15, 3))
for i in range(n_show):
    wafer = data.iloc[i][col_name]  # 取第 i 行的 waferMap
    wafer = np.array(wafer)         # 转成 numpy 数组

    plt.subplot(1, n_show, i + 1)
    plt.imshow(wafer, cmap="gray")
    plt.title(f"Sample {i}")
    plt.axis("off")

plt.tight_layout()
plt.show()
