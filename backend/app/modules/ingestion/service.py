import hashlib
import uuid

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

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


# --------------------------------------------------
# Dataset Ingestion
# --------------------------------------------------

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


# --------------------------------------------------
# Dataset Metadata
# --------------------------------------------------

def get_dataset_metadata(
    dataset_id: str,
    db: Session
):

    return get_dataset(db, dataset_id)


def get_all_datasets(db: Session):

    return list_datasets(db)


# --------------------------------------------------
# Dataset Loading
# --------------------------------------------------

def load_dataset_dataframe(
    dataset_id: str,
    db: Session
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

    return metadata, df


# --------------------------------------------------
# Dataset Preview
# --------------------------------------------------

def get_dataset_preview(
    dataset_id: str,
    db: Session,
    limit: int = 10
):

    metadata, df = load_dataset_dataframe(
        dataset_id,
        db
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


# --------------------------------------------------
# JSON Serialization Helper
# --------------------------------------------------

def make_json_safe(value):

    if value is None:
        return None

    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, (datetime, pd.Timestamp)):
        return value.isoformat()

    if isinstance(value, (str, int, float, bool)):
        return value

    return str(value)


# --------------------------------------------------
# Date Column Detection
# --------------------------------------------------

def detect_date_columns(df: pd.DataFrame):

    date_columns = []

    for column in df.columns:

        series = df[column]

        if pd.api.types.is_datetime64_any_dtype(series):
            date_columns.append(str(column))
            continue

        if not (
            pd.api.types.is_object_dtype(series)
            or pd.api.types.is_string_dtype(series)
        ):
            continue

        non_null = series.dropna()

        if non_null.empty:
            continue

        try:

            parsed = pd.to_datetime(
                non_null,
                errors="coerce"
            )

            valid_ratio = parsed.notna().mean()

            if valid_ratio >= 0.80:
                date_columns.append(str(column))

        except (ValueError, TypeError):
            continue

    return date_columns


# --------------------------------------------------
# Full Dataset Analysis
# --------------------------------------------------

def analyze_dataset(
    dataset_id: str,
    db: Session
):

    metadata, df = load_dataset_dataframe(
        dataset_id,
        db
    )

    # Basic information

    total_rows = int(df.shape[0])
    total_columns = int(df.shape[1])

    # Missing values

    missing_values = {}

    for column in df.columns:

        missing_values[str(column)] = int(
            df[column].isna().sum()
        )

    total_missing = sum(missing_values.values())

    # Duplicate rows

    duplicate_rows = int(
        df.duplicated().sum()
    )

    # Numerical statistics

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns

    numeric_summary = {}

    if len(numeric_columns) > 0:

        summary = df[numeric_columns].describe()

        for column in summary.columns:

            numeric_summary[str(column)] = {
                str(statistic): make_json_safe(value)
                for statistic, value in summary[column].items()
            }

    # Categorical statistics

    categorical_columns = df.select_dtypes(
        include=["object", "category", "bool"]
    ).columns

    categorical_summary = {}

    for column in categorical_columns:

        series = df[column]

        mode_values = series.mode(dropna=True)

        most_frequent = (
            make_json_safe(mode_values.iloc[0])
            if not mode_values.empty
            else None
        )

        categorical_summary[str(column)] = {
            "unique_values": int(series.nunique()),
            "most_frequent_value": most_frequent,
            "missing_values": int(series.isna().sum())
        }

    # Date detection

    date_columns = detect_date_columns(df)

    # Column information

    column_information = {}

    for column in df.columns:

        series = df[column]

        column_information[str(column)] = {
            "data_type": str(series.dtype),
            "non_null_values": int(series.notna().sum()),
            "missing_values": int(series.isna().sum()),
            "unique_values": int(series.nunique())
        }

    # Final response

    return {
        "dataset_id": dataset_id,
        "filename": metadata["original_filename"],

        "overview": {
            "total_rows": total_rows,
            "total_columns": total_columns,
            "total_missing_values": int(total_missing),
            "duplicate_rows": duplicate_rows,
            "memory_usage_bytes": int(
                df.memory_usage(deep=True).sum()
            )
        },

        "column_information": column_information,

        "missing_values": missing_values,

        "duplicate_rows": duplicate_rows,

        "numeric_summary": numeric_summary,

        "categorical_summary": categorical_summary,

        "date_columns": date_columns
    }