import pandas as pd


def detect_outliers(
    df: pd.DataFrame,
    method: str = "iqr",
    threshold: float = 3.0
) -> dict:
    """
    Detect outliers in numeric columns.

    Supported methods:
    - iqr
    - zscore
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if df.empty:
        raise ValueError("Cannot analyze an empty dataset.")

    if method not in {"iqr", "zscore"}:
        raise ValueError(
            f"Unsupported outlier detection method: {method}"
        )

    if threshold <= 0:
        raise ValueError("Threshold must be greater than zero.")

    numeric_df = df.select_dtypes(include="number")

    results = {}
    total_outliers = 0

    for column in numeric_df.columns:

        series = numeric_df[column].dropna()

        if series.empty:
            continue

        if method == "iqr":

            q1 = series.quantile(0.25)
            q3 = series.quantile(0.75)
            iqr = q3 - q1

            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr

            mask = (
                (numeric_df[column] < lower_bound)
                | (numeric_df[column] > upper_bound)
            )

        else:

            mean = series.mean()
            std = series.std()

            if pd.isna(std) or std == 0:
                continue

            z_scores = (
                numeric_df[column] - mean
            ) / std

            mask = z_scores.abs() > threshold

            lower_bound = mean - threshold * std
            upper_bound = mean + threshold * std

        outlier_values = numeric_df.loc[
            mask, column
        ].dropna()

        count = int(len(outlier_values))
        total_outliers += count

        results[str(column)] = {
            "outlier_count": count,
            "outlier_percentage": round(
                (count / len(series)) * 100, 2
            ),
            "lower_bound": float(lower_bound),
            "upper_bound": float(upper_bound),
            "outlier_values": [
                float(value)
                for value in outlier_values.tolist()
            ]
        }

    return {
        "method": method,
        "threshold": float(threshold),
        "total_outliers": total_outliers,
        "columns": results,
        "message": "Outlier detection completed successfully."
    }