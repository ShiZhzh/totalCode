import pandas as pd
from sklearn.manifold import TSNE
from sklearn.preprocessing import StandardScaler

def load_iris_data(filepath):
    column_names = ['sepal_length', 'sepal_width', 'petal_length', 'petal_width', 'species']
    return pd.read_csv(filepath, names=column_names)

def preprocess_data(df):
    X = df.iloc[:, :-1].values
    y = df.iloc[:, -1].values
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    return X_scaled, y

def apply_tsne(X, n_components):
    method = 'barnes_hut' if n_components == 2 else 'exact'
    base_kwargs = dict(
        n_components=n_components,
        perplexity=30,
        init='pca',
        learning_rate=200, 
        random_state=42,
        method=method
    )
    tsne = TSNE(max_iter=5000, **base_kwargs)
    return tsne.fit_transform(X)

def main():
    df = load_iris_data('iris/iris.data')
    X, y = preprocess_data(df)

    X_tsne_2d = apply_tsne(X, n_components=2)
    tsne_2d_df = pd.DataFrame(X_tsne_2d, columns=['TSNE1', 'TSNE2'])
    tsne_2d_df['species'] = y
    tsne_2d_df.to_csv('tsne_2d.csv', index=False)

    X_tsne_3d = apply_tsne(X, n_components=3)
    tsne_3d_df = pd.DataFrame(X_tsne_3d, columns=['TSNE1', 'TSNE2', 'TSNE3'])
    tsne_3d_df['species'] = y
    tsne_3d_df.to_csv('tsne_3d.csv', index=False)

if __name__ == "__main__":
    main()
