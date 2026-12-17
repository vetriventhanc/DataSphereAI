from fastapi import APIRouter

from backend.app.core.config import settings
from backend.app.shared.schemas import HealthResponse


router = APIRouter(
    prefix="/health",
    tags=["System Health"]
)


@router.get(
    "",
    response_model=HealthResponse,
    summary="Application health check"
)
async def health_check():

    return HealthResponse(
        status="healthy",
        application=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.APP_ENV
    )


@router.get("/ready")
async def readiness_check():

    return {
        "success": True,
        "message": "Application is ready"
    }