from typing import Any

from pydantic import BaseModel


class DatasetMetadata(BaseModel):

    dataset_id: str
    filename: str
    original_filename: str
    file_type: str
    file_size: int

    rows: int
    columns: int
    column_names: list[str]

    source: str
    status: str

    uploaded_at: str
    file_hash: str


class DatasetListResponse(BaseModel):

    success: bool
    total: int
    datasets: list[DatasetMetadata]


class DatasetPreviewResponse(BaseModel):

    success: bool
    dataset_id: str
    rows: int
    columns: int
    preview: list[dict[str, Any]]