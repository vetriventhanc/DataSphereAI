from frontend.services.api_client import api_client


def run_eda_analysis(
    dataset_id: str,
    correlation_method: str = "pearson",
    outlier_method: str = "iqr",
    outlier_threshold: float = 3.0
):
    """
    Request exploratory data analysis from the FastAPI backend.
    """

    payload = {
        "dataset_id": dataset_id,
        "correlation_method": correlation_method,
        "outlier_method": outlier_method,
        "outlier_threshold": outlier_threshold
    }

    return api_client.post(
        "/api/v1/eda/run",
        payload
    )