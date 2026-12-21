from frontend.services.api_client import api_client


# --------------------------------------------------
# Train Model
# --------------------------------------------------

def train_model(
    dataset_id: str,
    target_column: str,
    model_type: str = "random_forest",
    test_size: float = 0.2,
    random_state: int = 42,
    model_name: str | None = None,
):
    payload = {
        "dataset_id": dataset_id,
        "target_column": target_column,
        "model_type": model_type,
        "test_size": test_size,
        "random_state": random_state,
        "model_name": model_name,
    }

    return api_client.post(
        "/api/v1/ml/train",
        payload,
    )


# --------------------------------------------------
# Get All Trained Models
# --------------------------------------------------

def get_trained_models(
    limit: int = 100,
    offset: int = 0,
):
    return api_client.get(
        f"/api/v1/ml/models?limit={limit}&offset={offset}"
    )


# --------------------------------------------------
# Get Model Details
# --------------------------------------------------

def get_model_details(model_id: str):
    return api_client.get(
        f"/api/v1/ml/models/{model_id}"
    )


# --------------------------------------------------
# Get Models By Dataset
# --------------------------------------------------

def get_models_by_dataset(dataset_id: str):
    return api_client.get(
        f"/api/v1/ml/datasets/{dataset_id}/models"
    )


# --------------------------------------------------
# Generate Predictions
# --------------------------------------------------

def generate_predictions(
    model_id: str,
    records: list[dict],
):
    return api_client.post(
        f"/api/v1/ml/models/{model_id}/predict",
        {
            "records": records,
        },
    )