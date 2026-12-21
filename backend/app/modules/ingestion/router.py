from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Query,
    Depends
)

from sqlalchemy.orm import Session

from backend.app.database.dependencies import get_db

from backend.app.modules.ingestion.service import (
    ingest_dataset,
    get_all_datasets,
    get_dataset_metadata,
    get_dataset_preview,
    analyze_dataset,
    calculate_dataset_kpis,
    get_dataset_visualizations,
    generate_business_insights
)


router = APIRouter(
    prefix="/datasets",
    tags=["Dataset Management"]
)


# --------------------------------------------------
# Upload Dataset
# --------------------------------------------------

@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):

    try:

        contents = await file.read(
            100 * 1024 * 1024 + 1
        )

        result = ingest_dataset(
            original_filename=file.filename or "",
            file_bytes=contents,
            db=db
        )

        return {
            "success": True,
            "message": "Dataset uploaded successfully.",
            "data": result
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    finally:
        await file.close()


# --------------------------------------------------
# List Datasets
# --------------------------------------------------

@router.get("/")
async def list_datasets(
    db: Session = Depends(get_db)
):

    datasets = get_all_datasets(db)

    return {
        "success": True,
        "total": len(datasets),
        "datasets": datasets
    }


# --------------------------------------------------
# Dataset Details
# --------------------------------------------------

@router.get("/{dataset_id}")
async def dataset_details(
    dataset_id: str,
    db: Session = Depends(get_db)
):

    metadata = get_dataset_metadata(
        dataset_id,
        db
    )

    if metadata is None:

        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    return {
        "success": True,
        "data": metadata
    }


# --------------------------------------------------
# Dataset Preview
# --------------------------------------------------

@router.get("/{dataset_id}/preview")
async def dataset_preview(
    dataset_id: str,
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db)
):

    try:

        result = get_dataset_preview(
            dataset_id,
            db,
            limit
        )

        return {
            "success": True,
            "data": result
        }

    except ValueError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error


# --------------------------------------------------
# Full Dataset Analysis
# --------------------------------------------------

@router.get("/{dataset_id}/analysis")
async def dataset_analysis(
    dataset_id: str,
    db: Session = Depends(get_db)
):

    try:

        result = analyze_dataset(
            dataset_id,
            db
        )

        return {
            "success": True,
            "data": result
        }

    except ValueError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error
    


# --------------------------------------------------
# Executive KPI Metrics
# --------------------------------------------------

@router.get("/{dataset_id}/kpis")
async def dataset_kpis(
    dataset_id: str,
    db: Session = Depends(get_db)
):

    try:

        result = calculate_dataset_kpis(
            dataset_id,
            db
        )

        return {
            "success": True,
            "message": "Dataset KPI metrics calculated successfully.",
            "data": result
        }

    except ValueError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error


# --------------------------------------------------
# Executive Report Visualizations
# --------------------------------------------------

@router.get("/{dataset_id}/visualizations")
async def dataset_visualizations(
    dataset_id: str,
    db: Session = Depends(get_db)
):

    try:

        result = get_dataset_visualizations(
            dataset_id,
            db
        )

        return {
            "success": True,
            "message": "Dataset visualizations calculated successfully.",
            "data": result
        }

    except ValueError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error


# --------------------------------------------------
# Business Insights
# --------------------------------------------------

@router.get("/{dataset_id}/business-insights")
async def dataset_business_insights(
    dataset_id: str,
    db: Session = Depends(get_db)
):
    try:
        result = generate_business_insights(
            dataset_id,
            db
        )

        return {
            "success": True,
            "message": "Business insights generated successfully.",
            "data": result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error