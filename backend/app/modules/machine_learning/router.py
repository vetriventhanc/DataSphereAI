from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.database.dependencies import get_db

from backend.app.modules.machine_learning.schemas import (
    MLTrainingRequest,
    MLTrainingResponse,
    ModelListResponse,
    ModelStatusUpdateRequest,
    ModelStatusUpdateResponse,
    StoredModelResponse,
)

from backend.app.modules.machine_learning.services.training_service import (
    train_and_save_model,
)

from backend.app.modules.machine_learning.repositories.model_repository import (
    get_model_by_id,
    get_models_by_dataset,
    get_all_models,
    update_model_status,
)

from backend.app.modules.machine_learning.schemas import (
    PredictionRequest,
    PredictionResponse,
)

from backend.app.modules.machine_learning.services.prediction_service import (
    predict_with_model,
)


router = APIRouter(
    prefix="/ml",
    tags=["Machine Learning"],
)


# --------------------------------------------------
# Train Model
# --------------------------------------------------

@router.post(
    "/train",
    response_model=MLTrainingResponse,
)
async def train_machine_learning_model(
    request: MLTrainingRequest,
    db: Session = Depends(get_db),
):
    try:
        result = train_and_save_model(
            db=db,
            dataset_id=request.dataset_id,
            target_column=request.target_column,
            model_type=request.model_type,
            test_size=request.test_size,
            random_state=request.random_state,
            model_name=request.model_name,
        )

        return {
            "success": True,
            "message": "Machine learning model trained successfully.",
            "training_summary": result["training_summary"],
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error


# --------------------------------------------------
# List All Models
# --------------------------------------------------

@router.get(
    "/models",
    response_model=ModelListResponse,
)
async def list_trained_models(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    models = get_all_models(
        db=db,
        limit=limit,
        offset=offset,
    )

    return {
        "success": True,
        "total": len(models),
        "models": models,
    }


# --------------------------------------------------
# Get Model By ID
# --------------------------------------------------

@router.get(
    "/models/{model_id}",
    response_model=StoredModelResponse,
)
async def retrieve_trained_model(
    model_id: str,
    db: Session = Depends(get_db),
):
    model = get_model_by_id(
        db=db,
        model_id=model_id,
    )

    if model is None:
        raise HTTPException(
            status_code=404,
            detail="Trained model not found.",
        )

    return model


# --------------------------------------------------
# Get Models By Dataset
# --------------------------------------------------

@router.get(
    "/datasets/{dataset_id}/models",
    response_model=ModelListResponse,
)
async def retrieve_dataset_models(
    dataset_id: str,
    db: Session = Depends(get_db),
):
    models = get_models_by_dataset(
        db=db,
        dataset_id=dataset_id,
    )

    return {
        "success": True,
        "total": len(models),
        "models": models,
    }


# --------------------------------------------------
# Update Model Status
# --------------------------------------------------

@router.patch(
    "/models/{model_id}/status",
    response_model=ModelStatusUpdateResponse,
)
async def change_model_status(
    model_id: str,
    request: ModelStatusUpdateRequest,
    db: Session = Depends(get_db),
):
    model = update_model_status(
        db=db,
        model_id=model_id,
        status=request.status,
    )

    if model is None:
        raise HTTPException(
            status_code=404,
            detail="Trained model not found.",
        )

    return {
        "success": True,
        "message": "Model status updated successfully.",
        "model": model,
    }

# --------------------------------------------------
# Generate Predictions
# --------------------------------------------------

@router.post(
    "/models/{model_id}/predict",
    response_model=PredictionResponse,
)
async def generate_model_predictions(
    model_id: str,
    request: PredictionRequest,
    db: Session = Depends(get_db),
):
    try:
        result = predict_with_model(
            db=db,
            model_id=model_id,
            records=request.records,
        )

        return {
            "success": True,
            "message": "Predictions generated successfully.",
            **result,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error