from datetime import datetime

from sqlalchemy import select

from backend.app.database.session import SessionLocal
from backend.app.models.dataset import Dataset


def serialize_dataset(dataset: Dataset) -> dict:
    """
    Convert SQLAlchemy Dataset model into a dictionary.
    """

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
        "created_at": dataset.created_at.isoformat()
    }


def create_dataset(metadata: dict) -> dict:
    """
    Save dataset metadata into PostgreSQL.
    """

    uploaded_at = metadata.get("uploaded_at")

    if isinstance(uploaded_at, str):
        uploaded_at = datetime.fromisoformat(uploaded_at)

    dataset = Dataset(
        dataset_id=metadata["dataset_id"],
        filename=metadata["filename"],
        original_filename=metadata["original_filename"],
        file_type=metadata["file_type"],
        file_size=metadata["file_size"],
        rows=metadata["rows"],
        columns=metadata["columns"],
        column_names=metadata["column_names"],
        source=metadata.get("source", "local_upload"),
        status=metadata.get("status", "active"),
        file_hash=metadata["file_hash"],
        uploaded_at=uploaded_at
    )

    with SessionLocal() as session:

        try:
            session.add(dataset)
            session.commit()
            session.refresh(dataset)

            return serialize_dataset(dataset)

        except Exception:
            session.rollback()
            raise


def get_dataset(dataset_id: str):
    """
    Retrieve one dataset from PostgreSQL.
    """

    with SessionLocal() as session:

        statement = select(Dataset).where(
            Dataset.dataset_id == dataset_id
        )

        dataset = session.execute(
            statement
        ).scalar_one_or_none()

        if dataset is None:
            return None

        return serialize_dataset(dataset)


def list_datasets() -> list:
    """
    Retrieve all datasets from PostgreSQL.
    """

    with SessionLocal() as session:

        statement = select(Dataset).order_by(
            Dataset.uploaded_at.desc()
        )

        datasets = session.execute(
            statement
        ).scalars().all()

        return [
            serialize_dataset(dataset)
            for dataset in datasets
        ]