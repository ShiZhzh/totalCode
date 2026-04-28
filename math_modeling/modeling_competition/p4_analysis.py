import matplotlib.pyplot as plt
import pandas as pd
import shap
import xgboost as xgb
from sklearn.model_selection import train_test_split
plt.rcParams['font.sans-serif'] = ['SimSun', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 12
df = pd.read_csv("girl.csv")
# 构建目标变量 y（判断是否为T21/T18/T13异常）
df['AB_text'] = df['染色体的非整倍体'].astype(str)
df['AB_any'] = df['AB_text'].str.contains('T21|T18|T13', na=False).astype(int)
y = df['AB_any']
feature_cols = [
    '唯一比对的读段数', 'GC含量', '13号染色体的Z值', '18号染色体的Z值', '21号染色体的Z值',
    'X染色体的Z值', 'X染色体浓度', '13号染色体的GC含量', '18号染色体的GC含量',
    '21号染色体的GC含量', '被过滤掉读段数的比例', '原始读段数', '怀孕次数',
    '孕妇BMI', '检测孕周'
]
X = df[feature_cols].copy()
X['怀孕次数'] = pd.to_numeric(X['怀孕次数'], errors='coerce')
X['怀孕次数'] = X['怀孕次数'].fillna(X['怀孕次数'].median())
for col in X.columns:
    if X[col].isnull().any():
        X[col] = X[col].fillna(X[col].median())

# ==========模型训练 ==========
# 划分训练集和测试集（按孕妇ID划分更合理，这里先用简单划分）
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42, stratify=y)
# 初始化XGBoost模型
xgb_clf = xgb.XGBClassifier(
    n_estimators=200,
    learning_rate=0.05,
    max_depth=4,
    subsample=0.8,
    colsample_bytree=0.8,
    objective='binary:logistic',
    eval_metric='auc',
    random_state=42,
    scale_pos_weight=len(y_train[y_train==0]) / len(y_train[y_train==1])
)

xgb_clf.fit(X_train, y_train)
y_pred = xgb_clf.predict(X_test)

# ========== 特征重要性分析 ==========
importance = xgb_clf.feature_importances_
importance_df = pd.DataFrame({
    '特征名称': feature_cols,
    '重要性得分': importance
}).sort_values('重要性得分', ascending=False)
print("\n=== 特征重要性排序 ===")
print(importance_df)
# ========== SHAP模型解释 ==========
explainer = shap.TreeExplainer(xgb_clf)
shap_values = explainer.shap_values(X_test)
plt.figure(figsize=(10, 6))
shap.summary_plot(shap_values, X_test, plot_type="bar", feature_names=feature_cols)
plt.title("特征对异常判定的全局影响力（SHAP）")
plt.tight_layout()
#特征影响分布（蜂群图）
plt.figure(figsize=(10, 6))
shap.summary_plot(shap_values, X_test, feature_names=feature_cols)
plt.title("特征值与异常判定的关系（红色=增加异常概率，蓝色=降低）")
plt.tight_layout()
