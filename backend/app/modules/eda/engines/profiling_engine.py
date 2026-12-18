import pandas as pd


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
                (missing_count / total_rows) * 100, 2
            ),
            "unique_values": int(series.nunique()),
            "duplicate_values": int(
                series.count() - series.nunique()
            ),
            "memory_usage_bytes": int(
                series.memory_usage(index=False, deep=True)
            )
        })

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns.tolist()

    categorical_columns = df.select_dtypes(
        include=["object", "category", "string", "bool"]
    ).columns.tolist()

    datetime_columns = df.select_dtypes(
        include=["datetime", "datetimetz"]
    ).columns.tolist()

    total_missing = int(missing_by_column.sum())

    duplicate_rows = int(df.duplicated().sum())

    return {
        "dataset_overview": {
            "total_rows": int(total_rows),
            "total_columns": int(total_columns),
            "total_cells": int(total_cells),
            "total_missing_values": total_missing,
            "missing_percentage": round(
                (total_missing / total_cells) * 100, 2
            ) if total_cells else 0.0,
            "duplicate_rows": duplicate_rows,
            "memory_usage_bytes": int(
                df.memory_usage(index=True, deep=True).sum()
            )
        },
        "column_categories": {
            "numeric_columns": numeric_columns,
            "categorical_columns": categorical_columns,
            "datetime_columns": datetime_columns
        },
        "columns": column_profiles
    }