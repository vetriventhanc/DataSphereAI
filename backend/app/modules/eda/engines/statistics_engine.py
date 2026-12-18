import pandas as pd


def generate_descriptive_statistics(
    df: pd.DataFrame
) -> dict:
    """
    Generate descriptive statistics for numeric and
    categorical columns.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if df.empty:
        raise ValueError("Cannot analyze an empty dataset.")

    numeric_columns = df.select_dtypes(
        include="number"
    )

    categorical_columns = df.select_dtypes(
        include=["object", "category", "string", "bool"]
    )

    numeric_summary = {}

    for column in numeric_columns.columns:
        series = numeric_columns[column]

        numeric_summary[str(column)] = {
            "count": int(series.count()),
            "mean": _safe_float(series.mean()),
            "median": _safe_float(series.median()),
            "standard_deviation": _safe_float(series.std()),
            "variance": _safe_float(series.var()),
            "minimum": _safe_float(series.min()),
            "maximum": _safe_float(series.max()),
            "q1": _safe_float(series.quantile(0.25)),
            "q2": _safe_float(series.quantile(0.50)),
            "q3": _safe_float(series.quantile(0.75)),
            "skewness": _safe_float(series.skew()),
            "kurtosis": _safe_float(series.kurt())
        }

    categorical_summary = {}

    for column in categorical_columns.columns:
        series = categorical_columns[column]

        value_counts = series.value_counts(
            dropna=True
        )

        categorical_summary[str(column)] = {
            "count": int(series.count()),
            "unique_values": int(series.nunique()),
            "most_frequent_value": (
                str(value_counts.index[0])
                if not value_counts.empty
                else None
            ),
            "most_frequent_count": (
                int(value_counts.iloc[0])
                if not value_counts.empty
                else 0
            )
        }

    return {
        "numeric_statistics": numeric_summary,
        "categorical_statistics": categorical_summary
    }


def _safe_float(value):
    """Convert pandas/numpy numeric values into JSON-safe floats."""

    if pd.isna(value):
        return None

    return float(value)