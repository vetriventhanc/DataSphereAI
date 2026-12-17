from typing import Any

from pydantic import BaseModel


class APIResponse(BaseModel):
    success: bool
    message: str
    data: Any = None


class HealthResponse(BaseModel):
    status: str
    application: str
    version: str
    environment: str