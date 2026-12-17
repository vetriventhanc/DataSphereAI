from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend.app.api.router import api_router
from backend.app.core.config import settings
from backend.app.core.logging_config import setup_logging
from backend.app.shared.exceptions import DataSphereException


logger = setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("DataSphere AI starting...")
    logger.info("Environment: %s", settings.APP_ENV)

    yield

    logger.info("DataSphere AI shutting down...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Unified Data Science, Machine Learning "
        "and Artificial Intelligence Platform."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)


@app.exception_handler(DataSphereException)
async def datasphere_exception_handler(
    request: Request,
    exc: DataSphereException
):

    logger.error(
        "Application error: %s | Code: %s",
        exc.message,
        exc.code
    )

    return JSONResponse(
        status_code=400,
        content={
            "success": False,
            "error": {
                "code": exc.code,
                "message": exc.message
            }
        }
    )


@app.get("/")
async def root():

    return {
        "success": True,
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "message": "Welcome to DataSphere AI API",
        "documentation": "/docs"
    }


app.include_router(api_router)