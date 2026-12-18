from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from fastapi.responses import StreamingResponse

from sqlalchemy.orm import Session

from io import BytesIO

from backend.app.database.dependencies import get_db

from backend.app.modules.cleaning.schemas import (
    CleaningRequest,
    CleaningResponse
)

from backend.app.modules.cleaning.services.cleaning_service import (
    clean_dataset,
    export_cleaned_dataset
)


router = APIRouter(
    prefix="/cleaning",
    tags=["Data Cleaning"]
)


def get_cleaning_options(request: CleaningRequest) -> dict:
    return {
        "remove_duplicate_rows": request.remove_duplicate_rows,
        "missing_strategy": request.missing_strategy,
        "constant_value": request.constant_value,
        "trim_text": request.trim_text,
        "standardize_columns": request.standardize_columns,
        "numeric_columns": request.numeric_columns,
        "date_columns": request.date_columns
    }


@router.post("/run", response_model=CleaningResponse)
async def run_cleaning(
    request: CleaningRequest,
    db: Session = Depends(get_db)
):
    try:

        result = clean_dataset(
            dataset_id=request.dataset_id,
            db=db,
            **get_cleaning_options(request)
        )

        result.pop("cleaned_dataframe", None)

        return {
            "success": True,
            "message": "Dataset cleaning completed successfully.",
            "data": result
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error


@router.post("/export/csv")
async def export_cleaned_csv(
    request: CleaningRequest,
    db: Session = Depends(get_db)
):
    try:

        file_bytes, filename, media_type = (
            export_cleaned_dataset(
                dataset_id=request.dataset_id,
                db=db,
                export_format="csv",
                **get_cleaning_options(request)
            )
        )

        return StreamingResponse(
            BytesIO(file_bytes),
            media_type=media_type,
            headers={
                "Content-Disposition": (
                    f'attachment; filename="{filename}"'
                )
            }
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error


@router.post("/export/excel")
async def export_cleaned_excel(
    request: CleaningRequest,
    db: Session = Depends(get_db)
):
    try:

        file_bytes, filename, media_type = (
            export_cleaned_dataset(
                dataset_id=request.dataset_id,
                db=db,
                export_format="excel",
                **get_cleaning_options(request)
            )
        )

        return StreamingResponse(
            BytesIO(file_bytes),
            media_type=media_type,
            headers={
                "Content-Disposition": (
                    f'attachment; filename="{filename}"'
                )
            }
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error