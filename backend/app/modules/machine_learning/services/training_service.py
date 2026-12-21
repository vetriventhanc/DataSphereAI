from __future__ import annotations

import logging
import uuid

from pathlib import Path
from typing import Any, Optional

import joblib

from sqlalchemy.orm import Session

from backend.app.modules.ingestion.service import (
    load_dataset_dataframe,
)

from backend.app.modules.machine_learning.engines.training_engine import (
    train_model,
)

from backend.app.modules.machine_learning.repositories.model_repository import (
    create_model,
)


logger = logging.getLogger(__name__)


# --------------------------------------------------
# Storage Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[5]

MODEL_DIRECTORY = PROJECT_ROOT / "storage" / "models"


# --------------------------------------------------
# JSON Serialization
# --------------------------------------------------

def make_json_safe(value: Any) -> Any:
    """Convert values into JSON-compatible Python objects."""

    if isinstance(value, dict):
        return {
            str(key): make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            make_json_safe(item)
            for item in value
        ]

    if hasattr(value, "item"):
        return make_json_safe(value.item())

    if isinstance(value, (str, int, float, bool)) or value is None:
        return value

    return str(value)


# --------------------------------------------------
# Model Training Service
# --------------------------------------------------

def train_and_save_model(
    db: Session,
    dataset_id: str,
    target_column: str,
    model_type: str = "random_forest",
    test_size: float = 0.2,
    random_state: int = 42,
    model_name: Optional[str] = None,
) -> dict[str, Any]:
    """
    Load a dataset, train a machine learning model,
    save its artifact, and persist its metadata.
    """

    if not dataset_id:
        raise ValueError("Dataset ID is required.")

    if not target_column:
        raise ValueError("Target column is required.")

    # ----------------------------------------------
    # 1. Load Dataset
    # ----------------------------------------------

    metadata, df = load_dataset_dataframe(
        dataset_id,
        db,
    )

    if df.empty:
        raise ValueError("Cannot train on an empty dataset.")

    if target_column not in df.columns:
        raise ValueError(
            f"Target column '{target_column}' does not exist."
        )

    # ----------------------------------------------
    # 2. Train and Evaluate Model
    # ----------------------------------------------

    training_result = train_model(
        df=df,
        target_column=target_column,
        model_type=model_type,
        test_size=test_size,
        random_state=random_state,
    )

    pipeline = training_result["model"]

    metrics = make_json_safe(
        training_result["metrics"]
    )

    # ----------------------------------------------
    # 3. Prepare Model Metadata
    # ----------------------------------------------

    model_id = str(uuid.uuid4())

    algorithm = training_result["model_type"]

    task_type = training_result["task_type"]

    feature_columns = (
        training_result["numeric_columns"]
        + training_result["categorical_columns"]
    )

    final_model_name = (
        model_name
        or f"{algorithm}_{target_column}"
    )

    accuracy = (
        metrics.get("accuracy")
        if task_type == "classification"
        else None
    )

    model_parameters = {
        "test_size": test_size,
        "random_state": random_state,
        "n_estimators": (
            200 if algorithm == "random_forest" else None
        ),
    }

    # ----------------------------------------------
    # 4. Save Model Artifact
    # ----------------------------------------------

    MODEL_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )

    artifact_filename = f"{model_id}.joblib"

    artifact_path = (
        MODEL_DIRECTORY / artifact_filename
    )

    relative_artifact_path = (
        Path("storage") / "models" / artifact_filename
    )

    temporary_path = artifact_path.with_suffix(".tmp")

    try:

        joblib.dump(
            pipeline,
            temporary_path,
        )

        temporary_path.replace(artifact_path)

        # ------------------------------------------
        # 5. Save Model Metadata to PostgreSQL
        # ------------------------------------------

        model_data = {
            "model_id": model_id,
            "dataset_id": dataset_id,
            "model_name": final_model_name,
            "algorithm": algorithm,
            "task_type": task_type,
            "target_column": target_column,
            "feature_columns": feature_columns,
            "model_parameters": model_parameters,
            "evaluation_metrics": metrics,
            "training_rows": training_result["training_rows"],
            "testing_rows": training_result["testing_rows"],
            "accuracy": accuracy,
            "status": "trained",
            "artifact_path": relative_artifact_path.as_posix(),
        }

        saved_model = create_model(
            db,
            model_data,
        )

    except Exception:

        db.rollback()

        if artifact_path.exists():
            artifact_path.unlink()

        if temporary_path.exists():
            temporary_path.unlink()

        logger.exception(
            "Model training or persistence failed."
        )

        raise

    # ----------------------------------------------
    # 6. Return Training Summary
    # ----------------------------------------------

    return {
        "model": saved_model,
        "training_summary": {
            "model_id": model_id,
            "dataset_id": dataset_id,
            "dataset_filename": metadata.get("filename"),
            "model_name": final_model_name,
            "algorithm": algorithm,
            "task_type": task_type,
            "target_column": target_column,
            "feature_columns": feature_columns,
            "training_rows": training_result["training_rows"],
            "testing_rows": training_result["testing_rows"],
            "feature_count": training_result["feature_count"],
            "metrics": metrics,
            "artifact_path": relative_artifact_path.as_posix(),
            "status": "trained",
        },
    }