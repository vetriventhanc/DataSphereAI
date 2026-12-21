from fastapi import APIRouter

from backend.app.api.health import router as health_router

from backend.app.modules.nlp.router import router as nlp_router

from backend.app.modules.cleaning.router import router as cleaning_router

from backend.app.modules.eda.router import router as eda_router

from backend.app.modules.ingestion.router import (
    router as ingestion_router,
)

from backend.app.modules.machine_learning.router import (
    router as machine_learning_router,
)


api_router = APIRouter(
    prefix="/api/v1",
)


api_router.include_router(health_router)

api_router.include_router(ingestion_router)

api_router.include_router(cleaning_router)

api_router.include_router(eda_router)

api_router.include_router(machine_learning_router)

api_router.include_router(nlp_router)