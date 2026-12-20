import re

import pandas as pd


DATE_COLUMN_PATTERN = re.compile(
    r"date|datetime|time|timestamp|dob|birth_date",
    re.IGNORECASE
)


def detect_datetime_columns(df: pd.DataFrame) -> list:
    """
    Detect native datetime columns and date values stored as strings.

    String columns are classified as dates when at least 90% of their
    non-null sampled values can be parsed and their names or values
    provide date-related evidence.
    """

    datetime_columns = []

    for column in df.columns:

        series = df[column]

        # Already stored as a native datetime type.
        if pd.api.types.is_datetime64_any_dtype(series):

            datetime_columns.append(column)
            continue

        # Numeric columns should not be interpreted as dates.
        if pd.api.types.is_numeric_dtype(series):
            continue

        non_null = series.dropna()

        if non_null.empty:
            continue

        # Sample up to 100 values for efficient detection.
        sample = non_null.astype("string").head(100)

        parsed = pd.to_datetime(
            sample,
            errors="coerce",
            format="mixed"
        )

        valid_ratio = float(parsed.notna().mean())

        # Check whether the column name indicates date information.
        name_matches = bool(
            DATE_COLUMN_PATTERN.search(str(column))
        )

        # Look for recognizable date separators or month names.
        sample_text = sample.astype(str)

        value_matches = sample_text.str.contains(
            r"[-/]|[A-Za-z]{3,}",
            regex=True
        ).mean() >= 0.8

        if valid_ratio >= 0.9 and (
            name_matches or value_matches
        ):

            datetime_columns.append(column)

    return datetime_columns


def profile_dataframe(df: pd.DataFrame) -> dict:
    """
    Generate a comprehensive structural and data-quality profile.

    The original DataFrame is never modified.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if df.empty:
        raise ValueError("Cannot profile an empty dataset.")

    total_rows = len(df)
    total_columns = len(df.columns)
    total_cells = total_rows * total_columns

    missing_by_column = df.isna().sum()

    # Detect dates before assigning column categories.
    datetime_columns = detect_datetime_columns(df)

    column_profiles = []

    for column in df.columns:

        series = df[column]

        missing_count = int(series.isna().sum())

        column_profiles.append({
            "column_name": str(column),
            "data_type": str(series.dtype),
            "non_null_count": int(series.count()),
            "missing_count": missing_count,
            "missing_percentage": round(
                (missing_count / total_rows) * 100,
                2
            ),
            "unique_values": int(series.nunique()),
            "duplicate_values": int(
                series.count() - series.nunique()
            ),
            "memory_usage_bytes": int(
                series.memory_usage(
                    index=False,
                    deep=True
                )
            )
        })

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns.tolist()

    categorical_columns = [
        column
        for column in df.select_dtypes(
            include=["object", "category", "string", "bool"]
        ).columns.tolist()
        if column not in datetime_columns
    ]

    total_missing = int(missing_by_column.sum())

    duplicate_rows = int(df.duplicated().sum())

    return {
        "dataset_overview": {
            "total_rows": int(total_rows),
            "total_columns": int(total_columns),
            "total_cells": int(total_cells),
            "total_missing_values": total_missing,
            "missing_percentage": round(
                (total_missing / total_cells) * 100,
                2
            ) if total_cells else 0.0,
            "duplicate_rows": duplicate_rows,
            "memory_usage_bytes": int(
                df.memory_usage(
                    index=True,
                    deep=True
                ).sum()
            )
        },
        "column_categories": {
            "numeric_columns": numeric_columns,
            "categorical_columns": categorical_columns,
            "datetime_columns": datetime_columns
        },
        "columns": column_profiles
    }