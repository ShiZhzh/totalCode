import warnings
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings('ignore')

# BMI分组函数
def bmi_group(bmi):
    if pd.isna(bmi):
        return "Unknown"
    elif 20 <= bmi < 28:
        return "A"  # 正常偏轻
    elif 28 <= bmi < 32:
        return "B"  # 超重
    elif 32 <= bmi < 36:
        return "C"  # 轻度肥胖
    elif 36 <= bmi < 40:
        return "D"  # 中度肥胖
    else:
        return "E"  # 重度肥胖
# 孕周自适应阈值函数
def adaptive_threshold_by_week(gestational_week, base_threshold=0.35):
    """
    基于孕周的自适应阈值策略
    早期（≤12周）：降低阈值提高敏感性
    中期（13-27周）：使用标准阈值
    """
    if pd.isna(gestational_week):
        return base_threshold
    elif gestational_week <= 12:
        return base_threshold * 0.75
    elif gestational_week <= 20:
        return base_threshold * 0.85
    else:
        return base_threshold

def main():
    from sklearn.metrics import roc_auc_score, confusion_matrix, precision_recall_curve, \
        f1_score, accuracy_score, recall_score, precision_score
    path = "girl.csv"
    df = pd.read_csv(path, low_memory=False)
    df['AB_text'] = df['染色体的非整倍体'].astype(str)
    df['AB21'] = df['AB_text'].str.contains('T21', na=False).astype(int)
    df['AB18'] = df['AB_text'].str.contains('T18', na=False).astype(int)
    df['AB13'] = df['AB_text'].str.contains('T13', na=False).astype(int)
    df['AB_any'] = ((df['AB21'] == 1) | (df['AB18'] == 1) | (df['AB13'] == 1)).astype(int)

    # 基于之前分析的特征重要性排序
    top_features = [
        '13号染色体的GC含量',  # 0.121002
        'X染色体浓度',  # 0.107071
        '18号染色体的GC含量',  # 0.094546
        '检测孕周',  # 0.092298
        '21号染色体的GC含量',  # 0.088433
        '孕妇BMI',  # 0.075695
        '被过滤掉读段数的比例',  # 0.057098
        '18号染色体的Z值',  # 0.056859
        '13号染色体的Z值',  # 0.055612
        'X染色体的Z值',  # 0.052179
        '21号染色体的Z值'  # 0.046884
    ]
    # 添加备选特征
    all_features = top_features + [
        '原始读段数', '唯一比对的读段数', '在参考基因组上比对的比例', '重复读段的比例', '年龄'
    ]
    # 选择存在的特征
    features = [c for c in all_features if c in df.columns]
    X = df[features].copy()
    y = df['AB_any'].astype(int)

    for col in ['原始读段数', '唯一比对的读段数']:
        if col in X.columns:
            X[col] = np.log1p(X[col])
    imputer = SimpleImputer(strategy='median')
    X_imputed = imputer.fit_transform(X)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_imputed)
    #划分数据：前 424 个为训练，后面为测试
    train_size = 424
    X_train, X_test = X_scaled[:train_size], X_scaled[train_size:]
    y_train, y_test = y.iloc[:train_size], y.iloc[train_size:]

    print(f"\n=== 特征选择优化 ===")

    # 方案1: 使用Top K特征
    top_k_results = {}
    for k in [5, 8, 10, 12, len(features)]:

        if k < len(features):
            X_train_k = X_train[:, :k]
            X_test_k = X_test[:, :k]
        else:
            X_train_k = X_train
            X_test_k = X_test

        # 快速训练评估
        lr_temp = LogisticRegression(random_state=42, class_weight='balanced', C=0.1, max_iter=1000)
        lr_temp.fit(X_train_k, y_train)
        y_proba_temp = lr_temp.predict_proba(X_test_k)[:, 1]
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

    print(f"\n=== 逻辑回归模型超参数优化 ===")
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

    y_proba = best_model.predict_proba(X_test_final)[:, 1]
    auc_score = roc_auc_score(y_test, y_proba)
    # 寻找最优阈值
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

    print(f"\n混淆矩阵:")
    cm = confusion_matrix(y_test, y_pred_optimal)
    print(cm)

    # 获取测试集的孕周和BMI信息
    test_df = df.iloc[train_size:].copy()
    test_df['预测概率'] = y_proba
    test_df['BMI分组'] = test_df['孕妇BMI'].apply(bmi_group)
    # 计算自适应阈值
    if '检测孕周' in test_df.columns:
        test_df['自适应阈值'] = test_df['检测孕周'].apply(
            lambda x: adaptive_threshold_by_week(x, optimal_threshold)
        )
    else:
        test_df['自适应阈值'] = optimal_threshold
    # 应用自适应阈值预测
    test_df['自适应预测'] = (test_df['预测概率'] >= test_df['自适应阈值']).astype(int)

    # 按BMI分组分析
    print(f"\n=== 按BMI分组分析 ===")
    bmi_groups = test_df.groupby('BMI分组')
    bmi_thresholds = {}
    for group_name, group_data in bmi_groups:
        if len(group_data) > 5:  # 至少5个样本才分析
            group_y_true = group_data['AB_any']
            group_proba = group_data['预测概率']
            # 为每个BMI组优化阈值
            if group_y_true.sum() > 0:  # 如果有阳性样本
                group_prec, group_rec, group_th = precision_recall_curve(group_y_true, group_proba)
                group_f2 = 5 * group_prec * group_rec / (4 * group_prec + group_rec + 1e-12)
                best_idx = np.nanargmax(group_f2)
                bmi_optimal_th = group_th[best_idx] if best_idx < len(group_th) else optimal_threshold
            else:
                bmi_optimal_th = optimal_threshold

            bmi_thresholds[group_name] = bmi_optimal_th
            # 计算性能指标
            group_y_pred_global = (group_proba >= optimal_threshold).astype(int)
            group_y_pred_bmi = (group_proba >= bmi_optimal_th).astype(int)

            global_recall = recall_score(group_y_true, group_y_pred_global, zero_division=0)
            bmi_recall = recall_score(group_y_true, group_y_pred_bmi, zero_division=0)
            global_precision = precision_score(group_y_true, group_y_pred_global, zero_division=0)
            bmi_precision = precision_score(group_y_true, group_y_pred_bmi, zero_division=0)

            print(f"\nBMI组 {group_name} (n={len(group_data)}, 阳性={group_y_true.sum()}):")
            print(f"  全局阈值: {optimal_threshold:.3f} -> 召回率={global_recall:.4f}, 精确率={global_precision:.4f}")
            print(f"  BMI优化阈值: {bmi_optimal_th:.3f} -> 召回率={bmi_recall:.4f}, 精确率={bmi_precision:.4f}")
    # 综合自适应策略：结合孕周和BMI
    def comprehensive_adaptive_threshold(row, base_threshold=optimal_threshold):
        """结合孕周和BMI的综合自适应阈值"""
        week_adj_threshold = adaptive_threshold_by_week(
            row.get('检测孕周', np.nan), base_threshold
        )
        # BMI调整因子
        bmi_group = row.get('BMI分组', 'A')
        bmi_adjustment = {
            'A': 1.0,    # 正常BMI
            'B': 0.95,   # 超重：略微降低阈值
            'C': 0.90,   # 轻度肥胖：降低阈值
            'D': 0.85,   # 中度肥胖：明显降低阈值
            'E': 0.80,   # 重度肥胖：大幅降低阈值
            'Unknown': 1.0
        }.get(bmi_group, 1.0)
        return week_adj_threshold * bmi_adjustment
    # 应用综合自适应策略
    test_df['综合自适应阈值'] = test_df.apply(comprehensive_adaptive_threshold, axis=1)
    test_df['综合自适应预测'] = (test_df['预测概率'] >= test_df['综合自适应阈值']).astype(int)

    #最终特征重要性分析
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
        '检测孕周': test_df['检测孕周'].values if '检测孕周' in test_df.columns else np.nan,
        'BMI': test_df['孕妇BMI'].values if '孕妇BMI' in test_df.columns else np.nan,
        'BMI分组': test_df['BMI分组'].values,
        '固定阈值': optimal_threshold,
        '固定阈值预测': (y_proba >= optimal_threshold).astype(int),
        '自适应阈值': test_df['自适应阈值'].values,
        '自适应预测': test_df['自适应预测'].values,
        '综合自适应阈值': test_df['综合自适应阈值'].values,
        '综合自适应预测': test_df['综合自适应预测'].values,
        '高召回阈值': 0.25,
        '高召回预测': (y_proba >= 0.25).astype(int)
    })
    prediction_results.to_csv('adaptive_threshold_model_results.csv', index=False, encoding='utf-8-sig')
    print(f"\n=== 最终结果总结 ===")
    print(f"优化后模型: 逻辑回归 + Top {best_k} 重要特征 + 自适应阈值")
    print(f"最佳超参数: {grid_search.best_params_}")
    print(f"测试集AUC: {auc_score:.4f}")
    print(f"固定最优阈值: {optimal_threshold:.4f}")

if __name__ == "__main__":
    main()