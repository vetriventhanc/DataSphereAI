import json

import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.database.base import Base
from backend.app import models

from backend.app.modules.ingestion import service

from backend.app.modules.ingestion.processor import process_dataset

from backend.app.modules.ingestion.validators import (
    validate_filename,
    validate_file_size
)


@pytest.fixture
def db_session():

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False
    )

    db = TestingSession()

    try:
        yield db

    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_csv_processing():

    content = b"name,age\nAlice,25\nBob,30"

    df = process_dataset(content, ".csv")

    assert len(df) == 2
    assert len(df.columns) == 2


def test_json_processing():

    content = json.dumps([
        {"name": "Alice", "age": 25},
        {"name": "Bob", "age": 30}
    ]).encode()

    df = process_dataset(content, ".json")

    assert len(df) == 2


def test_invalid_extension():

    with pytest.raises(ValueError):
        validate_filename("dataset.exe")


def test_empty_file():

    with pytest.raises(ValueError):
        validate_file_size(b"")


def test_dataset_ingestion(
    db_session,
    tmp_path,
    monkeypatch
):

    monkeypatch.setattr(
        service,
        "DATASET_DIRECTORY",
        tmp_path
    )

    content = b"name,age\nAlice,25\nBob,30"

    result = service.ingest_dataset(
        "test_dataset.csv",
        content,
        db_session
    )

    assert result["rows"] == 2
    assert result["columns"] == 2
    assert result["file_type"] == "csv"
    assert result["status"] == "active"

    # Verify PostgreSQL-style metadata persistence.
    stored = service.get_dataset_metadata(
        result["dataset_id"],
        db_session
    )

    assert stored is not None
    assert stored["original_filename"] == "test_dataset.csv"

    # Verify dataset listing.
    datasets = service.get_all_datasets(db_session)

    assert len(datasets) == 1