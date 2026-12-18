import re
from typing import Any

import pandas as pd


def clean_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize column names into lowercase snake_case."""

    result = df.copy()

    columns = []

    for column in result.columns:
        name = str(column).strip().lower()
        name = re.sub(r"[^\w]+", "_", name)
        name = re.sub(r"_+", "_", name).strip("_")

        columns.append(name or "unnamed_column")

    if len(columns) != len(set(columns)):
        raise ValueError(
            "Column cleaning produced duplicate column names."
        )

    result.columns = columns

    return result


def trim_text_values(df: pd.DataFrame) -> pd.DataFrame:
    """Remove leading and trailing whitespace from text values."""

    result = df.copy()

    for column in result.select_dtypes(
        include=["object", "string"]
    ).columns:

        result[column] = result[column].map(
            lambda value: value.strip()
            if isinstance(value, str)
            else value
        )

    return result


def remove_duplicates(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Remove duplicate rows."""

    before = len(df)

    result = df.drop_duplicates().reset_index(drop=True)

    removed = before - len(result)

    return result, int(removed)


def handle_missing_values(
    df: pd.DataFrame,
    strategy: str = "none",
    constant_value: Any = None
) -> tuple[pd.DataFrame, int]:
    """
    Handle missing values.

    Supported strategies:
    none, drop, mean, median, mode, constant.
    """

    result = df.copy()

    missing_before = int(result.isna().sum().sum())

    if strategy == "none":
        return result, 0

    if strategy == "drop":

        result = result.dropna().reset_index(drop=True)

    elif strategy in {"mean", "median"}:

        numeric_columns = result.select_dtypes(
            include="number"
        ).columns

        for column in numeric_columns:

            if result[column].isna().any():

                if strategy == "mean":
                    fill_value = result[column].mean()
                else:
                    fill_value = result[column].median()

                if pd.notna(fill_value):
                    result[column] = result[column].fillna(
                        fill_value
                    )

    elif strategy == "mode":

        for column in result.columns:

            modes = result[column].mode(dropna=True)

            if not modes.empty:
                result[column] = result[column].fillna(
                    modes.iloc[0]
                )

    elif strategy == "constant":

        if constant_value is None:
            raise ValueError(
                "constant_value is required for constant strategy."
            )

        result = result.fillna(constant_value)

    else:

        raise ValueError(
            f"Unsupported missing-value strategy: {strategy}"
        )

    missing_after = int(result.isna().sum().sum())

    filled_or_removed = missing_before - missing_after

    return result, filled_or_removed


def convert_column_types(
    df: pd.DataFrame,
    numeric_columns: list[str] | None = None,
    date_columns: list[str] | None = None
) -> pd.DataFrame:
    """Convert selected columns to numeric or datetime."""

    result = df.copy()

    numeric_columns = numeric_columns or []
    date_columns = date_columns or []

    for column in numeric_columns:

        if column not in result.columns:
            raise ValueError(
                f"Column not found: {column}"
            )

        result[column] = pd.to_numeric(
            result[column],
            errors="coerce"
        )

    for column in date_columns:

        if column not in result.columns:
            raise ValueError(
                f"Column not found: {column}"
            )

        result[column] = pd.to_datetime(
            result[column],
            errors="coerce"
        )

    return result


def generate_cleaning_summary(
    original: pd.DataFrame,
    cleaned: pd.DataFrame,
    duplicates_removed: int,
    missing_values_handled: int
) -> dict:

    return {
        "original_rows": int(len(original)),
        "cleaned_rows": int(len(cleaned)),
        "original_columns": int(len(original.columns)),
        "cleaned_columns": int(len(cleaned.columns)),
        "duplicates_removed": int(duplicates_removed),
        "missing_values_handled": int(
            missing_values_handled
        ),
        "remaining_missing_values": int(
            cleaned.isna().sum().sum()
        ),
        "remaining_duplicate_rows": int(
            cleaned.duplicated().sum()
        )
    }


def clean_dataframe(
    df: pd.DataFrame,
    *,
    remove_duplicate_rows: bool = True,
    missing_strategy: str = "none",
    constant_value: Any = None,
    trim_text: bool = True,
    standardize_columns: bool = True,
    numeric_columns: list[str] | None = None,
    date_columns: list[str] | None = None
) -> tuple[pd.DataFrame, dict]:
    """
    Execute the complete cleaning pipeline.

    The original DataFrame is never modified.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if df.empty:
        raise ValueError("Cannot clean an empty dataset.")

    original = df.copy(deep=True)

    cleaned = df.copy(deep=True)

    duplicates_removed = 0
    missing_values_handled = 0

    if trim_text:
        cleaned = trim_text_values(cleaned)

    if standardize_columns:
        cleaned = clean_column_names(cleaned)

    cleaned, missing_values_handled = handle_missing_values(
        cleaned,
        strategy=missing_strategy,
        constant_value=constant_value
    )

    if remove_duplicate_rows:

        cleaned, duplicates_removed = remove_duplicates(
            cleaned
        )

    cleaned = convert_column_types(
        cleaned,
        numeric_columns=numeric_columns,
        date_columns=date_columns
    )

    summary = generate_cleaning_summary(
        original=original,
        cleaned=cleaned,
        duplicates_removed=duplicates_removed,
        missing_values_handled=missing_values_handled
    )

    return cleaned, summary