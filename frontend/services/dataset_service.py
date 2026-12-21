from frontend.services.api_client import api_client


def upload_dataset(uploaded_file):
    return api_client.upload(
        "/api/v1/datasets/upload",
        uploaded_file
    )


def get_datasets():
    return api_client.get(
        "/api/v1/datasets/"
    )


def get_dataset_details(dataset_id: str):
    return api_client.get(
        f"/api/v1/datasets/{dataset_id}"
    )


def get_dataset_preview(dataset_id: str, limit: int = 10):
    return api_client.get(
        f"/api/v1/datasets/{dataset_id}/preview?limit={limit}"
    )


def get_dataset_analysis(dataset_id: str):
    return api_client.get(
        f"/api/v1/datasets/{dataset_id}/analysis"
    )

def get_dataset_kpis(dataset_id: str):
    return api_client.get(
        f"/api/v1/datasets/{dataset_id}/kpis"
    )

def get_dataset_visualizations(dataset_id: str):
    return api_client.get(
        f"/api/v1/datasets/{dataset_id}/visualizations"
    )

def get_dataset_business_insights(dataset_id: str):
    return api_client.get(
        f"/api/v1/datasets/{dataset_id}/business-insights"
    )