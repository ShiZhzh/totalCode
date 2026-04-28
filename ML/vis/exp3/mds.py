import pandas as pd
from sklearn.manifold import MDS
from sklearn.preprocessing import StandardScaler

def load_iris_data(filepath):
    """加载鸢尾花数据"""
    column_names = ['sepal_length', 'sepal_width', 'petal_length', 'petal_width', 'species']
    data = pd.read_csv(filepath, names=column_names)
    return data

def preprocess_data(data):
    """数据预处理：分离特征与标签并标准化"""
    X = data.iloc[:, :-1].values
    y = data.iloc[:, -1].values
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    return X_scaled, y, scaler

def apply_mds(X, n_components=2, random_state=42):
    """应用 MDS 降维"""
    mds = MDS(
        n_components=n_components,
        metric=True,
        n_init=4,
        max_iter=300,
        eps=1e-3,
        dissimilarity='euclidean',
        random_state=random_state
    )
    X_mds = mds.fit_transform(X)
    return X_mds, mds

def main():
    filepath = 'iris/iris.data'
    data = load_iris_data(filepath)
    X_scaled, y, _ = preprocess_data(data)

    # 2D
    X_mds_2d, _ = apply_mds(X_scaled, n_components=2)
    mds_2d_df = pd.DataFrame(X_mds_2d, columns=['MDS1', 'MDS2'])
    mds_2d_df['species'] = y
    mds_2d_df.to_csv('mds_2d.csv', index=False)

    # 3D
    X_mds_3d, _ = apply_mds(X_scaled, n_components=3)
    mds_3d_df = pd.DataFrame(X_mds_3d, columns=['MDS1', 'MDS2', 'MDS3'])
    mds_3d_df['species'] = y
    mds_3d_df.to_csv('mds_3d.csv', index=False)

if __name__ == "__main__":
    main()
