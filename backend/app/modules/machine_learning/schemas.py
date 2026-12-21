from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, ConfigDict


class MLTrainingRequest(BaseModel):

    dataset_id: str = Field(..., min_length=1)

    target_column: str = Field(..., min_length=1)

    model_type: Literal[
        "random_forest",
        "logistic_regression",
        "linear_regression",
    ] = "random_forest"

    test_size: float = Field(default=0.2, gt=0, lt=1)

    random_state: int = Field(default=42, ge=0)

    model_name: Optional[str] = Field(
        default=None,
        max_length=150,
    )


class MLTrainingSummary(BaseModel):

    model_id: str
    dataset_id: str
    dataset_filename: Optional[str] = None
    model_name: str
    algorithm: str
    task_type: str
    target_column: str
    feature_columns: list[str]
    training_rows: int
    testing_rows: int
    feature_count: int
    metrics: dict[str, Any]
    artifact_path: str
    status: str


class MLTrainingResponse(BaseModel):

    success: bool = True

    message: str = "Model trained successfully."

    training_summary: MLTrainingSummary


class StoredModelResponse(BaseModel):

    model_id: str
    dataset_id: str
    model_name: str
    algorithm: str
    task_type: str
    target_column: str
    feature_columns: list[str]
    model_parameters: dict[str, Any]
    evaluation_metrics: dict[str, Any]
    training_rows: int
    testing_rows: int
    accuracy: Optional[float] = None
    status: str
    artifact_path: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ModelListResponse(BaseModel):

    success: bool = True

    total: int

    models: list[StoredModelResponse]


class ModelStatusUpdateRequest(BaseModel):

    status: Literal["trained", "archived"]


class ModelStatusUpdateResponse(BaseModel):

    success: bool = True

    message: str

    model: StoredModelResponse


# --------------------------------------------------
# Prediction Request
# --------------------------------------------------

class PredictionRequest(BaseModel):

    records: list[dict[str, Any]] = Field(
        ...,
        min_length=1,
        description="Records containing the model's required feature columns.",
    )


# --------------------------------------------------
# Prediction Response
# --------------------------------------------------

class PredictionResponse(BaseModel):

    success: bool = True

    message: str = "Predictions generated successfully."

    model_id: str

    model_name: str

    algorithm: str

    task_type: str

    target_column: str

    prediction_count: int

    predictions: list[Any]