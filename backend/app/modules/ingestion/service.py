import hashlib
import uuid

from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from backend.app.core.config import PROJECT_ROOT

from backend.app.modules.ingestion.processor import process_dataset

from backend.app.modules.ingestion.validators import (
    validate_filename,
    validate_file_size,
    validate_dataframe
)

from backend.app.modules.ingestion.repositories.dataset_repository import (
    create_dataset,
    get_dataset,
    list_datasets
)


DATASET_DIRECTORY = PROJECT_ROOT / "storage" / "datasets"


def ingest_dataset(
    original_filename: str,
    file_bytes: bytes,
    db: Session
):

    validate_file_size(file_bytes)

    extension = validate_filename(original_filename)

    df = process_dataset(file_bytes, extension)

    validate_dataframe(df)

    dataset_id = str(uuid.uuid4())

    stored_filename = f"{dataset_id}{extension}"

    DATASET_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    dataset_path = DATASET_DIRECTORY / stored_filename

    metadata = {
        "dataset_id": dataset_id,
        "filename": stored_filename,
        "original_filename": Path(original_filename).name,
        "file_type": extension.replace(".", ""),
        "file_size": len(file_bytes),
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "column_names": [
            str(column) for column in df.columns
        ],
        "source": "local_upload",
        "status": "active",
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "file_hash": hashlib.sha256(file_bytes).hexdigest()
    }

    try:

        dataset_path.write_bytes(file_bytes)

        return create_dataset(db, metadata)

    except Exception:
        dataset_path.unlink(missing_ok=True)
        raise


def get_dataset_metadata(
    dataset_id: str,
    db: Session
):

    return get_dataset(db, dataset_id)


def get_all_datasets(db: Session):

    return list_datasets(db)


def get_dataset_preview(
    dataset_id: str,
    db: Session,
    limit: int = 10
):

    metadata = get_dataset(db, dataset_id)

    if metadata is None:
        raise ValueError("Dataset not found.")

    dataset_path = DATASET_DIRECTORY / metadata["filename"]

    if not dataset_path.is_file():
        raise ValueError("Dataset file is missing.")

    df = process_dataset(
        dataset_path.read_bytes(),
        f".{metadata['file_type']}"
    )

    return {
        "dataset_id": dataset_id,
        "rows": metadata["rows"],
        "columns": metadata["columns"],
        "preview": df.head(limit).astype(object).where(
            df.notna(),
            None
        ).to_dict(orient="records")
    }