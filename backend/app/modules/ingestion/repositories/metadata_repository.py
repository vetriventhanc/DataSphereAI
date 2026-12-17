from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.dataset import Dataset


def serialize_dataset(dataset: Dataset) -> dict:
    """Convert a Dataset ORM object into an API-friendly dictionary."""

    return {
        "dataset_id": dataset.dataset_id,
        "filename": dataset.filename,
        "original_filename": dataset.original_filename,
        "file_type": dataset.file_type,
        "file_size": dataset.file_size,
        "rows": dataset.rows,
        "columns": dataset.columns,
        "column_names": dataset.column_names,
        "source": dataset.source,
        "status": dataset.status,
        "file_hash": dataset.file_hash,
        "uploaded_at": dataset.uploaded_at.isoformat(),
        "created_at": dataset.created_at.isoformat(),
    }


def save_metadata(db: Session, metadata: dict) -> dict:
    """Save dataset metadata in PostgreSQL."""

    try:
        dataset = Dataset(
            dataset_id=metadata["dataset_id"],
            filename=metadata["filename"],
            original_filename=metadata["original_filename"],
            file_type=metadata["file_type"],
            file_size=metadata["file_size"],
            rows=metadata["rows"],
            columns=metadata["columns"],
            column_names=metadata["column_names"],
            source=metadata["source"],
            status=metadata["status"],
            file_hash=metadata["file_hash"],
            uploaded_at=datetime.fromisoformat(metadata["uploaded_at"]),
        )

        db.add(dataset)
        db.commit()
        db.refresh(dataset)

        return serialize_dataset(dataset)

    except Exception:
        db.rollback()
        raise


def get_metadata(db: Session, dataset_id: str):
    """Retrieve one dataset from PostgreSQL."""

    dataset = db.get(Dataset, dataset_id)

    if dataset is None:
        return None

    return serialize_dataset(dataset)


def list_metadata(db: Session) -> list:
    """Retrieve all datasets from PostgreSQL."""

    statement = select(Dataset).order_by(
        Dataset.uploaded_at.desc()
    )

    datasets = db.scalars(statement).all()

    return [
        serialize_dataset(dataset)
        for dataset in datasets
    ]