import pandas as pd
import xgboost as xgb
from sklearn.model_selection import train_test_split

# 读取数据
df = pd.read_csv('man.csv')

# 假设第22列为目标变量
target_idx = 21
target_col = df.columns[target_idx]
X = df.drop(columns=[target_col])
y = df[target_col]

# 若有非数值型特征则独热编码
X = pd.get_dummies(X)

# 保留原始列名和列序号的对应关系
original_cols = list(df.drop(columns=[target_col]).columns)
col_idx_map = {col: idx for idx, col in enumerate(original_cols)}

# 划分训练/测试集
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 建模
model = xgb.XGBRegressor(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# 特征重要性排序
importances = model.feature_importances_
features = X.columns

# 映射回原始列名和序号
feat_imp = []
for f, imp in zip(features, importances):
    # 对于独热编码列，取前缀（原始列名）
    orig_col = f.split('_')[0]
    orig_idx = col_idx_map.get(orig_col, None)
    feat_imp.append((f, imp, orig_idx))

# 排序并输出
feat_imp_sorted = sorted(feat_imp, key=lambda x: x[1], reverse=True)
print("Top 10重要特征（显示原始列序号）:")
for i, (f, imp, idx) in enumerate(feat_imp_sorted[:10], 1):
    print(f"{i}. 列名: {f}, 重要性: {imp:.4f}, 原始列序号: {idx}")