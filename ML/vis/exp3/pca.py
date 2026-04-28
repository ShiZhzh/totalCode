import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

def load_iris_data(filepath):
    """加载鸢尾花数据"""
    column_names = ['sepal_length', 'sepal_width', 'petal_length', 'petal_width', 'species']
    data = pd.read_csv(filepath, names=column_names)
    return data

def preprocess_data(data):
    """数据预处理"""
    # 分离特征和标签
    X = data.iloc[:, :-1].values  # 前4列是特征
    y = data.iloc[:, -1].values   # 最后一列是标签
    
    # 标准化特征
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    return X_scaled, y, scaler

def apply_pca(X, n_components=3):
    """应用PCA降维"""
    pca = PCA(n_components=n_components)
    X_pca = pca.fit_transform(X)
    return X_pca, pca

def analyze_components(pca, feature_names):
    """返回主成分的系数矩阵DataFrame"""
    components_df = pd.DataFrame(
        pca.components_.T,
        columns=[f'PC{i+1}' for i in range(pca.n_components_)],
        index=feature_names
    )
    return components_df

def main():
    """主函数"""
    # 1. 加载数据
    filepath = 'iris/iris.data'
    data = load_iris_data(filepath)
    # 2. 数据预处理
    X_scaled, y, scaler = preprocess_data(data)
    # 3. 分别进行2D和3D PCA
    X_pca_2d, pca2 = apply_pca(X_scaled, n_components=2)
    X_pca_3d, pca3 = apply_pca(X_scaled, n_components=3)
    # 4. 仅输出主成分系数矩阵（2D 和 3D）
    feature_names = ['萼片长度', '萼片宽度', '花瓣长度', '花瓣宽度']
    comp2 = analyze_components(pca2, feature_names)
    comp3 = analyze_components(pca3, feature_names)
    print(comp2)
    print(comp3)
    # 5. 保存PCA结果
    pca_2d_df = pd.DataFrame(X_pca_2d, columns=['PC1', 'PC2'])
    pca_2d_df['species'] = y
    pca_2d_df.to_csv('pca_2d.csv', index=False)

    pca_3d_df = pd.DataFrame(X_pca_3d, columns=['PC1', 'PC2', 'PC3'])
    pca_3d_df['species'] = y
    pca_3d_df.to_csv('pca_3d.csv', index=False)

if __name__ == "__main__":
    main()
