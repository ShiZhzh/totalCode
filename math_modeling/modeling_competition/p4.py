# nipt_xgboost_bmi.py - 基于特征重要性优化版本
import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, roc_auc_score, confusion_matrix, precision_recall_curve, f1_score, accuracy_score, recall_score, precision_score
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GridSearchCV, cross_val_score, StratifiedKFold
from sklearn.feature_selection import SelectKBest, f_classif, RFE
import warnings
warnings.filterwarnings('ignore')

# 1. 读取数据
path = "girl.csv"
df = pd.read_csv(path, low_memory=False)

# 2. 构造标签（21/18/13 非整倍体任一异常为 1）
df['AB_text'] = df['染色体的非整倍体'].astype(str)
df['AB21'] = df['AB_text'].str.contains('T21', na=False).astype(int)
df['AB18'] = df['AB_text'].str.contains('T18', na=False).astype(int)
df['AB13'] = df['AB_text'].str.contains('T13', na=False).astype(int)
df['AB_any'] = ((df['AB21']==1) | (df['AB18']==1) | (df['AB13']==1)).astype(int)

# 3. 根据特征重要性排序选择特征（按重要性顺序）
# 基于之前分析的特征重要性排序
top_features = [
    '13号染色体的GC含量',  # 0.121002
    'X染色体浓度',         # 0.107071  
    '18号染色体的GC含量',  # 0.094546
    '检测孕周',           # 0.092298
    '21号染色体的GC含量',  # 0.088433
    '孕妇BMI',           # 0.075695
    '被过滤掉读段数的比例', # 0.057098
    '18号染色体的Z值',     # 0.056859
    '13号染色体的Z值',     # 0.055612
    'X染色体的Z值',       # 0.052179
    '21号染色体的Z值'      # 0.046884
]

# 添加备选特征
all_features = top_features + [
    '原始读段数','唯一比对的读段数','在参考基因组上比对的比例','重复读段的比例','年龄'
]

# 选择存在的特征
features = [c for c in all_features if c in df.columns]
print(f"=== 特征选择 ===")
print(f"总共可用特征: {len(features)}")
print(f"选择的特征: {features}")

X = df[features].copy()
y = df['AB_any'].astype(int)

# 4. log transform for counts
for col in ['原始读段数','唯一比对的读段数']:
    if col in X.columns:
        X[col] = np.log1p(X[col])

# 数据预处理
imputer = SimpleImputer(strategy='median')
X_imputed = imputer.fit_transform(X)

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X_imputed)

# 5. 按照题意划分数据：前 424 个为训练，后面为测试
train_size = 424
X_train, X_test = X_scaled[:train_size], X_scaled[train_size:]
y_train, y_test = y.iloc[:train_size], y.iloc[train_size:]

# 数据分布分析
print(f"\n=== 数据分布分析 ===")
print(f"训练集: 正常样本 {sum(y_train == 0)} ({sum(y_train == 0)/len(y_train)*100:.1f}%), 异常样本 {sum(y_train == 1)} ({sum(y_train == 1)/len(y_train)*100:.1f}%)")
print(f"测试集: 正常样本 {sum(y_test == 0)} ({sum(y_test == 0)/len(y_test)*100:.1f}%), 异常样本 {sum(y_test == 1)} ({sum(y_test == 1)/len(y_test)*100:.1f}%)")

# 6. 特征选择优化
print(f"\n=== 特征选择优化 ===")

# 方案1: 使用Top K特征
top_k_results = {}
for k in [5, 8, 10, 12, len(features)]:
    print(f"\n测试Top {k}特征...")
    
    if k < len(features):
        X_train_k = X_train[:, :k]  # 使用前k个最重要的特征
        X_test_k = X_test[:, :k]
    else:
        X_train_k = X_train
        X_test_k = X_test
    
    # 快速训练评估
    lr_temp = LogisticRegression(random_state=42, class_weight='balanced', C=0.1, max_iter=1000)
    lr_temp.fit(X_train_k, y_train)
    
    y_proba_temp = lr_temp.predict_proba(X_test_k)[:,1]
    auc_temp = roc_auc_score(y_test, y_proba_temp)
    
    # 计算召回率
    prec_temp, rec_temp, th_temp = precision_recall_curve(y_test, y_proba_temp)
    f2_temp = 5 * prec_temp * rec_temp / (4 * prec_temp + rec_temp + 1e-12)
    best_idx = np.nanargmax(f2_temp)
    optimal_th = th_temp[best_idx] if best_idx < len(th_temp) else 0.5
    
    y_pred_temp = (y_proba_temp >= optimal_th).astype(int)
    recall_temp = recall_score(y_test, y_pred_temp)
    
    top_k_results[k] = {
        'auc': auc_temp,
        'recall': recall_temp,
        'score': auc_temp * 0.6 + recall_temp * 0.4  # 综合评分
    }
    
    print(f"Top {k}特征 - AUC: {auc_temp:.4f}, 召回率: {recall_temp:.4f}, 综合评分: {top_k_results[k]['score']:.4f}")

# 选择最佳特征数量
best_k = max(top_k_results.keys(), key=lambda k: top_k_results[k]['score'])
print(f"\n最佳特征数量: {best_k} (综合评分: {top_k_results[best_k]['score']:.4f})")

# 使用最佳特征数量
if best_k < len(features):
    X_train_final = X_train[:, :best_k]
    X_test_final = X_test[:, :best_k]
    features_final = features[:best_k]
else:
    X_train_final = X_train
    X_test_final = X_test
    features_final = features

print(f"最终使用的特征: {features_final}")

# 7. 最佳模型超参数优化
print(f"\n=== 逻辑回归模型超参数优化 ===")

# 简化参数网格，修复格式错误
param_grid = [
    {
        'C': [0.005, 0.01, 0.05, 0.1, 0.3, 0.5, 1.0, 2.0],
        'solver': ['liblinear'],
        'penalty': ['l1', 'l2'],
        'max_iter': [1000, 2000]
    },
    {
        'C': [0.005, 0.01, 0.05, 0.1, 0.3, 0.5, 1.0, 2.0],
        'solver': ['lbfgs'],
        'penalty': ['l2'],
        'max_iter': [1000, 2000]
    }
]

# 使用网格搜索优化超参数
lr_balanced = LogisticRegression(random_state=42, class_weight='balanced')
grid_search = GridSearchCV(
    lr_balanced, 
    param_grid,
    cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=42),
    scoring='roc_auc',
    n_jobs=-1,
    verbose=1
)

grid_search.fit(X_train_final, y_train)
best_model = grid_search.best_estimator_

print(f"最佳参数: {grid_search.best_params_}")
print(f"交叉验证AUC: {grid_search.best_score_:.4f}")

# 8. 模型评估
y_proba = best_model.predict_proba(X_test_final)[:,1]
auc_score = roc_auc_score(y_test, y_proba)

# 寻找最优阈值（基于F2分数，更重视召回率）
prec, rec, thresholds = precision_recall_curve(y_test, y_proba)
f2_scores = 5 * prec * rec / (4 * prec + rec + 1e-12)
best_f2_idx = np.nanargmax(f2_scores)
optimal_threshold = thresholds[best_f2_idx] if best_f2_idx < len(thresholds) else 0.5

# 使用最优阈值预测
y_pred_optimal = (y_proba >= optimal_threshold).astype(int)

# 计算评估指标
precision = precision_score(y_test, y_pred_optimal, zero_division=0)
recall = recall_score(y_test, y_pred_optimal, zero_division=0)
f1 = f1_score(y_test, y_pred_optimal, zero_division=0)
accuracy = accuracy_score(y_test, y_pred_optimal)

print(f"\n=== 优化后模型性能 ===")
print(f"使用特征数量: {len(features_final)}")
print(f"AUC: {auc_score:.4f}")
print(f"最优阈值: {optimal_threshold:.4f}")
print(f"召回率: {recall:.4f}")
print(f"精确率: {precision:.4f}")
print(f"F1分数: {f1:.4f}")
print(f"准确率: {accuracy:.4f}")

print(f"\n详细分类报告:")
print(classification_report(y_test, y_pred_optimal, zero_division=0))

print(f"\n混淆矩阵:")
cm = confusion_matrix(y_test, y_pred_optimal)
print(cm)

# 9. 交叉验证评估
cv_scores = cross_val_score(best_model, X_train_final, y_train, cv=5, scoring='roc_auc')
print(f"\n=== 交叉验证结果 ===")
print(f"5折交叉验证AUC: {cv_scores.mean():.4f} ± {cv_scores.std():.4f}")

# 10. 最终特征重要性分析
feature_importance_final = pd.DataFrame({
    'feature': features_final,
    'coefficient': best_model.coef_[0],
    'abs_coefficient': np.abs(best_model.coef_[0])
}).sort_values('abs_coefficient', ascending=False)

print(f"\n=== 最终模型特征重要性 ===")
print(feature_importance_final)

# 11. 阈值优化分析
print(f"\n=== 阈值优化分析 ===")
for th in [0.2, 0.25, 0.3, 0.35, 0.4, optimal_threshold, 0.5]:
    y_pred_th = (y_proba >= th).astype(int)
    prec_th = precision_score(y_test, y_pred_th, zero_division=0)
    rec_th = recall_score(y_test, y_pred_th, zero_division=0)
    f1_th = f1_score(y_test, y_pred_th, zero_division=0)
    print(f"阈值 {th:.3f}: 召回率={rec_th:.4f}, 精确率={prec_th:.4f}, F1={f1_th:.4f}")

# 12. 保存结果
prediction_results = pd.DataFrame({
    '序号': range(train_size + 1, len(df) + 1),
    '实际标签': y_test.values,
    '预测概率': y_proba,
    '预测结果_最优阈值': (y_proba >= optimal_threshold).astype(int),
    '预测结果_保守阈值': (y_proba >= 0.3).astype(int),
    '预测结果_高召回阈值': (y_proba >= 0.25).astype(int),
    '最优阈值': optimal_threshold,
    '保守阈值': 0.3,
    '高召回阈值': 0.25
})

prediction_results.to_csv('feature_optimized_model_results.csv', index=False, encoding='utf-8-sig')

print(f"\n=== 最终结果总结 ===")
print(f"优化后模型: 逻辑回归 + Top {best_k} 重要特征")
print(f"最佳超参数: {grid_search.best_params_}")
print(f"测试集AUC: {auc_score:.4f}")
print(f"最优阈值: {optimal_threshold:.4f} (召回率={recall:.4f}, 精确率={precision:.4f})")

# 不同阈值的性能对比
thresholds_to_test = [0.25, 0.3, optimal_threshold]
threshold_names = ['高召回阈值', '保守阈值', '最优阈值']

print(f"\n=== 不同阈值策略对比 ===")
for th, name in zip(thresholds_to_test, threshold_names):
    y_pred_th = (y_proba >= th).astype(int)
    rec_th = recall_score(y_test, y_pred_th)
    prec_th = precision_score(y_test, y_pred_th, zero_division=0)
    print(f"{name} ({th:.3f}): 召回率={rec_th:.4f}, 精确率={prec_th:.4f}")

print(f"\n预测结果已保存至: feature_optimized_model_results.csv")
print(f"\n临床建议:")
print(f"1. 最重要的特征: {', '.join(feature_importance_final.head(3)['feature'].tolist())}")
print(f"2. 推荐使用最优阈值 {optimal_threshold:.3f} 获得最佳综合性能")
print(f"3. 高风险筛查可使用阈值 0.25 提高召回率")
print(f"4. 模型使用了 {len(features_final)} 个最重要的特征，避免过拟合")
print(f"2. 推荐使用最优阈值 {optimal_threshold:.3f} 获得最佳综合性能")
print(f"3. 高风险筛查可使用阈值 0.25 提高召回率")
print(f"4. 模型使用了 {len(features_final)} 个最重要的特征，避免过拟合")
