from typing import Literal

from pydantic import BaseModel, Field


class EDARequest(BaseModel):
    dataset_id: str = Field(..., min_length=1)

    correlation_method: Literal[
        "pearson",
        "spearman",
        "kendall"
    ] = "pearson"

    outlier_method: Literal[
        "iqr",
        "zscore"
    ] = "iqr"

    outlier_threshold: float = Field(
        default=3.0,
        gt=0
    )


class EDAResponse(BaseModel):
    success: bool
    message: str
    data: dict