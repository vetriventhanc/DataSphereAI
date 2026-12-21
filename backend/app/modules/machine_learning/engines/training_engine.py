from __future__ import annotations

from typing import Any

import pandas as pd

from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from backend.app.modules.machine_learning.engines.preprocessing_engine import (
    prepare_features,
)


def detect_task_type(target: pd.Series) -> str:
    """Determine whether the target represents classification or regression."""

    if not isinstance(target, pd.Series):
        raise TypeError("Target must be a pandas Series.")

    if target.empty:
        raise ValueError("Target column cannot be empty.")

    if pd.api.types.is_numeric_dtype(target):
        if target.nunique() <= 10:
            return "classification"
        return "regression"

    return "classification"


def train_model(
    df: pd.DataFrame,
    target_column: str,
    model_type: str = "random_forest",
    test_size: float = 0.2,
    random_state: int = 42,
) -> dict[str, Any]:
    """
    Train and evaluate a classification or regression model.

    Preprocessing is fitted only on the training data to prevent leakage.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if df.empty:
        raise ValueError("Cannot train on an empty dataset.")

    if not 0 < test_size < 1:
        raise ValueError("test_size must be between 0 and 1.")

    prepared = prepare_features(df, target_column)

    X = prepared["X"]
    y = prepared["y"]

    if X.shape[1] == 0:
        raise ValueError("At least one feature column is required.")

    if y.nunique() < 2:
        raise ValueError("Target must contain at least two distinct values.")

    task_type = detect_task_type(y)

    if task_type == "classification":
        if model_type not in {"random_forest", "logistic_regression"}:
            raise ValueError(
                "Classification supports random_forest "
                "and logistic_regression."
            )

        if model_type == "random_forest":
            estimator = RandomForestClassifier(
                n_estimators=200,
                random_state=random_state,
                class_weight="balanced",
            )
        else:
            estimator = LogisticRegression(
                max_iter=1000,
                class_weight="balanced",
                random_state=random_state,
            )

        class_counts = y.value_counts()

        stratify = (
            y
            if class_counts.min() >= 2
            and len(y) * test_size >= y.nunique()
            else None
        )

    else:
        if model_type not in {"random_forest", "linear_regression"}:
            raise ValueError(
                "Regression supports random_forest "
                "and linear_regression."
            )

        if model_type == "random_forest":
            estimator = RandomForestRegressor(
                n_estimators=200,
                random_state=random_state,
                n_jobs=-1,
            )
        else:
            estimator = LinearRegression()

        stratify = None

    try:
        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y,
            test_size=test_size,
            random_state=random_state,
            stratify=stratify,
        )
    except ValueError as error:
        raise ValueError(
            f"Unable to split the dataset: {error}"
        ) from error

    # Clone the preprocessing pipeline so each training run
    # starts with a fresh, unfitted transformer.
    preprocessor = clone(prepared["preprocessor"])

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("model", estimator),
        ]
    )

    pipeline.fit(X_train, y_train)

    predictions = pipeline.predict(X_test)

    if task_type == "classification":
        metrics = {
            "accuracy": round(
                float(accuracy_score(y_test, predictions)), 4
            ),
            "classification_report": classification_report(
                y_test,
                predictions,
                output_dict=True,
                zero_division=0,
            ),
            "confusion_matrix": confusion_matrix(
                y_test,
                predictions,
            ).tolist(),
        }

    else:
        mse = mean_squared_error(y_test, predictions)

        metrics = {
            "r2_score": round(float(r2_score(y_test, predictions)), 4),
            "mean_absolute_error": round(
                float(mean_absolute_error(y_test, predictions)), 4
            ),
            "mean_squared_error": round(float(mse), 4),
            "root_mean_squared_error": round(float(mse ** 0.5), 4),
        }

    return {
        "task_type": task_type,
        "model_type": model_type,
        "target_column": target_column,
        "training_rows": int(len(X_train)),
        "testing_rows": int(len(X_test)),
        "feature_count": int(X.shape[1]),
        "numeric_columns": prepared["numeric_columns"],
        "categorical_columns": prepared["categorical_columns"],
        "metrics": metrics,
        "model": pipeline,
    }