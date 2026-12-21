import pytest

import pandas as pd

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.database.base import Base
from backend.app.models.trained_model import TrainedModel
from backend.app.modules.ingestion.service import load_dataset_dataframe

from backend.app.modules.machine_learning.services import training_service

from backend.app.modules.machine_learning.services.training_service import (
    train_and_save_model,
)


@pytest.fixture
def db_session():

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def sample_dataframe():

    return pd.DataFrame({
        "age": [22, 25, 28, 32, 35, 40, 45, 50, 55, 60,
                23, 27, 31, 36, 42, 47, 52, 57, 62, 65],
        "income": [20000, 25000, 30000, 35000, 40000,
                   45000, 50000, 55000, 60000, 65000,
                   22000, 28000, 33000, 38000, 43000,
                   48000, 53000, 58000, 63000, 68000],
        "purchased": [
            0, 0, 0, 0, 0, 1, 1, 1, 1, 1,
            0, 0, 0, 0, 1, 1, 1, 1, 1, 1,
        ],
    })


@pytest.fixture
def mock_dataset(
    monkeypatch,
    sample_dataframe,
):

    def fake_loader(dataset_id, db):

        if dataset_id != "dataset-test-001":
            raise ValueError("Dataset not found.")

        metadata = {
            "filename": "sample.csv",
            "rows": len(sample_dataframe),
            "columns": len(sample_dataframe.columns),
        }

        return metadata, sample_dataframe.copy()

    monkeypatch.setattr(
        training_service,
        "load_dataset_dataframe",
        fake_loader,
    )


@pytest.fixture
def temporary_model_storage(
    monkeypatch,
    tmp_path,
):

    model_directory = tmp_path / "models"

    monkeypatch.setattr(
        training_service,
        "MODEL_DIRECTORY",
        model_directory,
    )

    return model_directory


def test_successful_model_training(
    db_session,
    mock_dataset,
    temporary_model_storage,
):

    result = train_and_save_model(
        db=db_session,
        dataset_id="dataset-test-001",
        target_column="purchased",
    )

    summary = result["training_summary"]

    assert summary["task_type"] == "classification"
    assert summary["algorithm"] == "random_forest"
    assert summary["status"] == "trained"
    assert summary["training_rows"] > 0
    assert summary["testing_rows"] > 0


def test_model_metadata_saved(
    db_session,
    mock_dataset,
    temporary_model_storage,
):

    result = train_and_save_model(
        db=db_session,
        dataset_id="dataset-test-001",
        target_column="purchased",
    )

    model_id = result["training_summary"]["model_id"]

    saved_model = db_session.get(
        TrainedModel,
        model_id,
    )

    assert saved_model is not None
    assert saved_model.algorithm == "random_forest"
    assert saved_model.task_type == "classification"
    assert saved_model.status == "trained"
    assert saved_model.accuracy is not None


def test_model_artifact_saved(
    db_session,
    mock_dataset,
    temporary_model_storage,
):

    result = train_and_save_model(
        db=db_session,
        dataset_id="dataset-test-001",
        target_column="purchased",
    )

    artifact_path = (
    temporary_model_storage
    / f"{result['training_summary']['model_id']}.joblib"
)       

    assert artifact_path.exists()


def test_invalid_dataset_id(
    db_session,
    temporary_model_storage,
):

    with pytest.raises(ValueError, match="Dataset not found"):

        train_and_save_model(
            db=db_session,
            dataset_id="invalid-dataset",
            target_column="purchased",
        )

    assert db_session.query(TrainedModel).count() == 0


def test_invalid_target_column(
    db_session,
    mock_dataset,
    temporary_model_storage,
):

    with pytest.raises(ValueError, match="does not exist"):

        train_and_save_model(
            db=db_session,
            dataset_id="dataset-test-001",
            target_column="invalid_target",
        )

    assert db_session.query(TrainedModel).count() == 0


def test_invalid_model_type(
    db_session,
    mock_dataset,
    temporary_model_storage,
):

    with pytest.raises(ValueError, match="supports"):

        train_and_save_model(
            db=db_session,
            dataset_id="dataset-test-001",
            target_column="purchased",
            model_type="linear_regression",
        )

    assert db_session.query(TrainedModel).count() == 0


def test_regression_training(
    db_session,
    sample_dataframe,
    temporary_model_storage,
    monkeypatch,
):

    regression_df = sample_dataframe.copy()

    regression_df["sales"] = [
        120, 135, 150, 165, 180,
        195, 210, 225, 240, 255,
        130, 145, 160, 175, 190,
        205, 220, 235, 250, 265,
    ]

    def fake_loader(dataset_id, db):
        return {
            "filename": "sales.csv",
            "rows": len(regression_df),
            "columns": len(regression_df.columns),
        }, regression_df.copy()

    monkeypatch.setattr(
        training_service,
        "load_dataset_dataframe",
        fake_loader,
    )

    result = train_and_save_model(
        db=db_session,
        dataset_id="dataset-test-001",
        target_column="sales",
        model_type="linear_regression",
    )

    summary = result["training_summary"]

    assert summary["task_type"] == "regression"
    assert summary["algorithm"] == "linear_regression"
    assert "r2_score" in summary["metrics"]

    saved_model = db_session.get(
        TrainedModel,
        summary["model_id"],
    )

    assert saved_model is not None
    assert saved_model.accuracy is None


def test_model_artifact_can_be_loaded(
    db_session,
    mock_dataset,
    temporary_model_storage,
):

    import joblib

    result = train_and_save_model(
        db=db_session,
        dataset_id="dataset-test-001",
        target_column="purchased",
    )

    artifact_file = (
        temporary_model_storage
        / f"{result['training_summary']['model_id']}.joblib"
    )

    loaded_model = joblib.load(artifact_file)

    assert hasattr(loaded_model, "predict")


def test_model_name_customization(
    db_session,
    mock_dataset,
    temporary_model_storage,
):

    result = train_and_save_model(
        db=db_session,
        dataset_id="dataset-test-001",
        target_column="purchased",
        model_name="Customer Purchase Predictor",
    )

    assert (
        result["training_summary"]["model_name"]
        == "Customer Purchase Predictor"
    )


def test_missing_target_does_not_create_artifact(
    db_session,
    mock_dataset,
    temporary_model_storage,
):

    with pytest.raises(ValueError):

        train_and_save_model(
            db=db_session,
            dataset_id="dataset-test-001",
            target_column="missing_column",
        )

    assert not list(temporary_model_storage.glob("*"))