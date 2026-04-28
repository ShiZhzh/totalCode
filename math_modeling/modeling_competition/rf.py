#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Gradient Boosted Trees (GBT) model in Python to replace the MATLAB hybrid KNN-Logistic approach.

- Reads training CSV (man_5.csv) and test CSV (man.csv)
- Selects columns by 1-based indices (same as your MATLAB script)
- Handles missing values by dropping rows with NaN in the selected columns
- Encodes 'code' as categorical (one-hot) and uses pw, bmi as numeric features
- Trains a HistGradientBoostingRegressor (handles missing values internally, tree-based so no scaling needed)
- Optionally tunes hyperparameters via cross-validation
- Evaluates on the test set and prints R2, RMSE, MAE, plus a sample of predictions

Usage example:
    python gbt_model.py \
        --train man_5.csv --test man.csv \
        --code-index 2 --pw-index 10 --bmi-index 11 --y-index 22 \
        --tune

Requirements:
    pip install -U numpy pandas scikit-learn
"""

import argparse
import sys
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, KFold
from sklearn.ensemble import HistGradientBoostingRegressor


def make_ohe():
    """
    OneHotEncoder compatibility across scikit-learn versions.
    - Newer versions: use sparse_output=False
    - Older versions: fall back to sparse=False
    """
    try:
        return OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    except TypeError:
        return OneHotEncoder(handle_unknown="ignore", sparse=False)


def load_and_clean(path: str, code_idx_1b: int, pw_idx_1b: int, bmi_idx_1b: int, y_idx_1b: int):
    """
    Load CSV with pandas, select columns by 1-based indices, coerce types, and drop rows with missing values
    in selected columns.
    """
    print(f'1. Loading and cleaning data from "{path}"...')
    df = pd.read_csv(path)

    # Convert 1-based -> 0-based indices (to match pandas)
    code_i = code_idx_1b - 1
    pw_i = pw_idx_1b - 1
    bmi_i = bmi_idx_1b - 1
    y_i = y_idx_1b - 1

    n_rows_original = len(df)

    # Extract and coerce columns
    code = df.iloc[:, code_i].astype("string")
    pw = pd.to_numeric(df.iloc[:, pw_i], errors="coerce")
    bmi = pd.to_numeric(df.iloc[:, bmi_i], errors="coerce")
    y = pd.to_numeric(df.iloc[:, y_i], errors="coerce")

    data = pd.DataFrame({
        "code": code,
        "pw": pw,
        "bmi": bmi,
        "y": y
    })

    # Drop rows with missing in any selected columns
    data_clean = data.dropna(subset=["code", "pw", "bmi", "y"]).copy()
    n_rows_clean = len(data_clean)
    print(f"  - Removed {n_rows_original - n_rows_clean} rows with missing values.")

    X = data_clean[["code", "pw", "bmi"]]
    y = data_clean["y"].astype(float)

    return X, y


def build_pipeline(random_state: int = 42):
    """
    Build preprocessing + model pipeline:
    - code: OneHotEncoder
    - pw, bmi: passthrough
    - Model: HistGradientBoostingRegressor (tree-based GBT, robust and fast)
    """
    preprocessor = ColumnTransformer(
        transformers=[
            ("code", make_ohe(), ["code"]),
            ("num", "passthrough", ["pw", "bmi"]),
        ],
        remainder="drop"
    )

    # Reasonable defaults; can be tuned with --tune
    gbt = HistGradientBoostingRegressor(
        learning_rate=0.05,
        max_iter=300,
        max_leaf_nodes=31,
        min_samples_leaf=20,
        l2_regularization=0.0,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=20,
        random_state=random_state
    )

    pipe = Pipeline(steps=[
        ("prep", preprocessor),
        ("model", gbt)
    ])
    return pipe


def tune_hyperparams(pipeline: Pipeline, X_train: pd.DataFrame, y_train: pd.Series, n_splits: int = 5,
                     random_state: int = 42):
    """
    Optional hyperparameter tuning with 5-fold CV.
    The grid is intentionally small to keep runtime manageable.
    """
    print("4. Tuning hyperparameters with cross-validation ...")

    param_grid = {
        "model__learning_rate": [0.03, 0.05, 0.1],
        "model__max_leaf_nodes": [15, 31, 63],
        "model__min_samples_leaf": [10, 20, 50],
        "model__max_iter": [300]
    }

    cv = KFold(n_splits=n_splits, shuffle=True, random_state=random_state)

    # Use negative_root_mean_squared_error for compatibility
    scoring_metric = "neg_root_mean_squared_error"

    # Fallback to neg_mean_squared_error if the above is not available
    try:
        gs = GridSearchCV(
            estimator=pipeline,
            param_grid=param_grid,
            scoring=scoring_metric,
            cv=cv,
            n_jobs=-1,
            verbose=1
        )
        gs.fit(X_train, y_train)
    except ValueError:
        # If neg_root_mean_squared_error is not available, use neg_mean_squared_error
        scoring_metric = "neg_mean_squared_error"
        gs = GridSearchCV(
            estimator=pipeline,
            param_grid=param_grid,
            scoring=scoring_metric,
            cv=cv,
            n_jobs=-1,
            verbose=1
        )
        gs.fit(X_train, y_train)

    if scoring_metric == "neg_root_mean_squared_error":
        print(f"  - Best CV RMSE = {-gs.best_score_:.4f}")
    else:
        print(f"  - Best CV RMSE = {np.sqrt(-gs.best_score_):.4f}")

    print(f"  - Best params: {gs.best_params_}")
    return gs.best_estimator_


def main():
    parser = argparse.ArgumentParser(
        description="GBT (HistGradientBoostingRegressor) pipeline for man_5.csv -> man.csv")
    parser.add_argument("--train", type=str, default="man_5.csv", help="Training CSV file path")
    parser.add_argument("--test", type=str, default="man.csv", help="Test CSV file path")
    parser.add_argument("--code-index", type=int, default=1, help="1-based column index for 'code'")
    parser.add_argument("--pw-index", type=int, default=9, help="1-based column index for 'pw'")
    parser.add_argument("--bmi-index", type=int, default=10, help="1-based column index for 'bmi'")
    parser.add_argument("--y-index", type=int, default=21, help="1-based column index for target 'y'")
    parser.add_argument("--tune", action="store_true", help="Enable hyperparameter tuning with CV")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--save-pred", type=str, default="", help="Optional path to save predictions CSV")
    args = parser.parse_args()

    np.random.seed(args.seed)

    # 1-2. Load training and test data (with cleaning)
    X_train, y_train = load_and_clean(
        args.train, args.code_index, args.pw_index, args.bmi_index, args.y_index
    )
    X_test, y_test = load_and_clean(
        args.test, args.code_index, args.pw_index, args.bmi_index, args.y_index
    )

    # 3. Build pipeline
    print("2. Building model (GBT) pipeline...")
    pipeline = build_pipeline(random_state=args.seed)

    # 4. Train (with optional tuning)
    if args.tune:
        model = tune_hyperparams(pipeline, X_train, y_train, n_splits=5, random_state=args.seed)
    else:
        print("3. Training model...")
        model = pipeline.fit(X_train, y_train)

    # 5. Predict on test
    print("5. Predicting on the test set...")
    y_pred = model.predict(X_test)
    # Clamp predictions to [0, 1] to mimic logistic output range
    y_pred = np.clip(y_pred, 0.0, 1.0)

    # 6. Evaluate - Fixed for compatibility with older scikit-learn versions
    residuals = y_test.values - y_pred
    mae = mean_absolute_error(y_test, y_pred)

    # Calculate RMSE compatible with all scikit-learn versions
    mse = mean_squared_error(y_test, y_pred)
    rmse = np.sqrt(mse)

    # r2_score handles constant y internally, but wrap just in case
    try:
        r2 = r2_score(y_test, y_pred)
    except Exception:
        r2 = float("nan")

    print("\n=====================================")
    print(f"Final Prediction Results (Test Samples: {len(y_pred)}):")
    print(f"  R²   = {r2:.4f}")
    print(f"  RMSE = {rmse:.4f}")
    print(f"  MAE  = {mae:.4f}")
    print("=====================================\n")

    # 7. Display sample predictions
    results = pd.DataFrame({
        "pw": X_test["pw"].values,
        "bmi": X_test["bmi"].values,
        "Actual": y_test.values,
        "Predicted": y_pred,
        "Residual": residuals
    })
    print("Sample of prediction results:")
    print(results.head(20).to_string(index=False))

    # 8. Optionally save predictions
    if args.save_pred:
        out_path = args.save_pred
        try:
            results.to_csv(out_path, index=False)
            print(f'\nPredictions saved to: "{out_path}"')
        except Exception as e:
            print(f"Failed to save predictions to {out_path}: {e}", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()