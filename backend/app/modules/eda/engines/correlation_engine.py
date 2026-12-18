import pandas as pd


def generate_correlation_analysis(
    df: pd.DataFrame,
    method: str = "pearson"
) -> dict:
    """
    Generate correlation analysis for numeric columns.

    Supported methods:
    - pearson
    - spearman
    - kendall
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if df.empty:
        raise ValueError("Cannot analyze an empty dataset.")

    if method not in {"pearson", "spearman", "kendall"}:
        raise ValueError(
            f"Unsupported correlation method: {method}"
        )

    numeric_df = df.select_dtypes(include="number")

    if numeric_df.shape[1] < 2:
        return {
            "method": method,
            "columns": numeric_df.columns.tolist(),
            "correlation_matrix": {},
            "strong_correlations": [],
            "message": "At least two numeric columns are required."
        }

    correlation = numeric_df.corr(method=method)

    correlation_matrix = {
        str(column): {
            str(index): (
                None if pd.isna(value) else round(float(value), 6)
            )
            for index, value in correlation[column].items()
        }
        for column in correlation.columns
    }

    strong_correlations = []

    for i, column_a in enumerate(correlation.columns):
        for column_b in correlation.columns[i + 1:]:

            value = correlation.loc[column_a, column_b]

            if pd.isna(value):
                continue

            if abs(value) >= 0.7:
                strong_correlations.append({
                    "column_1": str(column_a),
                    "column_2": str(column_b),
                    "correlation": round(float(value), 6),
                    "strength": (
                        "strong positive"
                        if value >= 0.7
                        else "strong negative"
                    )
                })

    return {
        "method": method,
        "columns": [str(column) for column in correlation.columns],
        "correlation_matrix": correlation_matrix,
        "strong_correlations": strong_correlations,
        "message": "Correlation analysis completed successfully."
    }