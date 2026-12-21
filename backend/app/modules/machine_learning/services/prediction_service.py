from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from sqlalchemy.orm import Session

from backend.app.modules.machine_learning.repositories.model_repository import (
    get_model_by_id,
)


# --------------------------------------------------
# Storage Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[5]


# --------------------------------------------------
# Prediction Service
# --------------------------------------------------

def predict_with_model(
    db: Session,
    model_id: str,
    records: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Load a trained model and generate predictions
    for incoming records.
    """

    # ----------------------------------------------
    # 1. Validate Input
    # ----------------------------------------------

    if not records:
        raise ValueError("Prediction records cannot be empty.")

    if not isinstance(records, list):
        raise ValueError("Records must be provided as a list.")

    try:
        input_df = pd.DataFrame(records)
    except (TypeError, ValueError) as error:
        raise ValueError("Invalid prediction records.") from error

    if input_df.empty:
        raise ValueError("Prediction data is empty.")

    if input_df.columns.duplicated().any():
        raise ValueError("Duplicate feature columns are not allowed.")

    if input_df.isnull().all(axis=1).any():
        raise ValueError("Prediction records cannot contain entirely empty rows.")

    # ----------------------------------------------
    # 2. Retrieve Model Metadata
    # ----------------------------------------------

    stored_model = get_model_by_id(
        db=db,
        model_id=model_id,
    )

    if stored_model is None:
        raise ValueError("Trained model not found.")

    if stored_model.status != "trained":
        raise ValueError("Only trained models can generate predictions.")

    if not stored_model.artifact_path:
        raise ValueError("Model artifact path is missing.")

    # ----------------------------------------------
    # 3. Validate Artifact Path
    # ----------------------------------------------

    artifact_relative_path = Path(stored_model.artifact_path)

    if artifact_relative_path.is_absolute():
        raise ValueError("Invalid model artifact path.")

    artifact_path = (
        PROJECT_ROOT / artifact_relative_path
    ).resolve()

    model_directory = (
        PROJECT_ROOT / "storage" / "models"
    ).resolve()

    if not artifact_path.is_relative_to(model_directory):
        raise ValueError("Model artifact path is outside model storage.")

    if not artifact_path.is_file():
        raise ValueError("Model artifact file is missing.")

    # ----------------------------------------------
    # 4. Load Trained Model
    # ----------------------------------------------

    try:
        pipeline = joblib.load(artifact_path)

    except Exception as error:
        raise ValueError(
            "Unable to load the trained model artifact."
        ) from error

    # ----------------------------------------------
    # 5. Validate Feature Columns
    # ----------------------------------------------

    expected_columns = stored_model.feature_columns

    missing_columns = [
        column
        for column in expected_columns
        if column not in input_df.columns
    ]

    unexpected_columns = [
        column
        for column in input_df.columns
        if column not in expected_columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required features: {missing_columns}"
        )

    if unexpected_columns:
        raise ValueError(
            f"Unexpected features: {unexpected_columns}"
        )

    # Preserve the original training feature order.
    input_df = input_df[expected_columns]

    # ----------------------------------------------
    # 6. Generate Predictions
    # ----------------------------------------------

    try:
        predictions = pipeline.predict(input_df)

    except Exception as error:
        raise ValueError(
            f"Prediction failed: {error}"
        ) from error

    # ----------------------------------------------
    # 7. Return Prediction Results
    # ----------------------------------------------

    prediction_values = [
        value.item() if hasattr(value, "item") else value
        for value in predictions
    ]

    return {
        "model_id": model_id,
        "model_name": stored_model.model_name,
        "algorithm": stored_model.algorithm,
        "task_type": stored_model.task_type,
        "target_column": stored_model.target_column,
        "prediction_count": len(prediction_values),
        "predictions": prediction_values,
    }