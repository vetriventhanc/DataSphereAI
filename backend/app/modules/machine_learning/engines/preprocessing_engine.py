from __future__ import annotations

from typing import Any

import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def detect_feature_columns(
    df: pd.DataFrame,
) -> dict[str, list[str]]:
    """
    Identify numerical and categorical feature columns.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if df.empty:
        raise ValueError("Cannot process an empty dataset.")

    numeric_columns = df.select_dtypes(
        include=["number"]
    ).columns.tolist()

    categorical_columns = df.select_dtypes(
        include=["object", "category", "string", "bool"]
    ).columns.tolist()

    return {
        "numeric_columns": numeric_columns,
        "categorical_columns": categorical_columns,
    }


def build_preprocessing_pipeline(
    numeric_columns: list[str],
    categorical_columns: list[str],
) -> ColumnTransformer:
    """
    Build preprocessing transformers.

    Numerical:
        Median imputation + standard scaling.

    Categorical:
        Most-frequent imputation + one-hot encoding.
    """

    transformers = []

    if numeric_columns:
        numeric_pipeline = Pipeline(
            steps=[
                (
                    "imputer",
                    SimpleImputer(strategy="median"),
                ),
                (
                    "scaler",
                    StandardScaler(),
                ),
            ]
        )

        transformers.append(
            (
                "numeric",
                numeric_pipeline,
                numeric_columns,
            )
        )

    if categorical_columns:
        categorical_pipeline = Pipeline(
            steps=[
                (
                    "imputer",
                    SimpleImputer(strategy="most_frequent"),
                ),
                (
                    "encoder",
                    OneHotEncoder(
                        handle_unknown="ignore",
                        sparse_output=False,
                    ),
                ),
            ]
        )

        transformers.append(
            (
                "categorical",
                categorical_pipeline,
                categorical_columns,
            )
        )

    if not transformers:
        raise ValueError(
            "No supported feature columns were found."
        )

    return ColumnTransformer(
        transformers=transformers,
        remainder="drop",
    )


def prepare_features(
    df: pd.DataFrame,
    target_column: str,
) -> dict[str, Any]:
    """
    Separate features and target and build preprocessing pipeline.

    The returned pipeline must be fitted on training data only.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if df.empty:
        raise ValueError("Cannot prepare an empty dataset.")

    if target_column not in df.columns:
        raise ValueError(
            f"Target column '{target_column}' was not found."
        )

    if len(df.columns) < 2:
        raise ValueError(
            "Dataset must contain at least one feature and one target."
        )

    if df[target_column].isna().any():
        raise ValueError(
            "Target column contains missing values. "
            "Remove or handle these rows before training."
        )

    X = df.drop(columns=[target_column]).copy()
    y = df[target_column].copy()

    detected = detect_feature_columns(X)

    numeric_columns = detected["numeric_columns"]
    categorical_columns = detected["categorical_columns"]

    preprocessing_pipeline = build_preprocessing_pipeline(
        numeric_columns=numeric_columns,
        categorical_columns=categorical_columns,
    )

    return {
        "X": X,
        "y": y,
        "preprocessor": preprocessing_pipeline,
        "numeric_columns": numeric_columns,
        "categorical_columns": categorical_columns,
        "feature_count": len(X.columns),
        "target_column": target_column,
        "row_count": len(df),
    }