from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database.dependencies import get_db

from backend.app.modules.eda.schemas import (
    EDARequest,
    EDAResponse
)

from backend.app.modules.eda.services.eda_service import run_eda


router = APIRouter(
    prefix="/eda",
    tags=["Exploratory Data Analysis"]
)


@router.post("/run", response_model=EDAResponse)
async def run_eda_analysis(
    request: EDARequest,
    db: Session = Depends(get_db)
):
    try:

        result = run_eda(
            dataset_id=request.dataset_id,
            db=db,
            correlation_method=request.correlation_method,
            outlier_method=request.outlier_method,
            outlier_threshold=request.outlier_threshold
        )

        return {
            "success": True,
            "message": "Exploratory data analysis completed successfully.",
            "data": result
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error