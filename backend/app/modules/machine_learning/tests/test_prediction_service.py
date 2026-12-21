import pytest
import joblib
import pandas as pd

from types import SimpleNamespace
from sklearn.pipeline import Pipeline
from sklearn.dummy import DummyClassifier
from sklearn.preprocessing import StandardScaler

from backend.app.modules.machine_learning.services import prediction_service
from backend.app.modules.machine_learning.services.prediction_service import (
    predict_with_model,
)


@pytest.fixture
def fake_db():
    return object()


@pytest.fixture
def sample_model(tmp_path, monkeypatch):

    model_directory = tmp_path / "storage" / "models"
    model_directory.mkdir(parents=True)

    artifact_path = model_directory / "model-test-001.joblib"

    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("model", DummyClassifier(strategy="most_frequent")),
    ])

    training_df = pd.DataFrame({
        "age": [20, 25, 30, 35],
        "income": [20000, 25000, 30000, 35000],
    })

    training_target = [0, 0, 1, 1]

    pipeline.fit(training_df, training_target)

    joblib.dump(pipeline, artifact_path)

    monkeypatch.setattr(
        prediction_service,
        "PROJECT_ROOT",
        tmp_path,
    )

    model = SimpleNamespace(
        model_id="model-test-001",
        model_name="Test Classifier",
        algorithm="random_forest",
        task_type="classification",
        target_column="purchased",
        feature_columns=["age", "income"],
        status="trained",
        artifact_path="storage/models/model-test-001.joblib",
    )

    return model


@pytest.fixture
def mock_model_lookup(monkeypatch, sample_model):

    monkeypatch.setattr(
        prediction_service,
        "get_model_by_id",
        lambda db, model_id: (
            sample_model
            if model_id == sample_model.model_id
            else None
        ),
    )

    return sample_model


def test_successful_predictions(
    fake_db,
    mock_model_lookup,
):

    records = [
        {"age": 28, "income": 28000},
        {"age": 42, "income": 42000},
    ]

    result = predict_with_model(
        db=fake_db,
        model_id="model-test-001",
        records=records,
    )

    assert result["prediction_count"] == 2
    assert len(result["predictions"]) == 2
    assert result["model_name"] == "Test Classifier"


def test_missing_model_returns_error(fake_db, monkeypatch):

    monkeypatch.setattr(
        prediction_service,
        "get_model_by_id",
        lambda db, model_id: None,
    )

    with pytest.raises(
        ValueError,
        match="Trained model not found",
    ):

        predict_with_model(
            db=fake_db,
            model_id="unknown-model",
            records=[{"age": 25, "income": 25000}],
        )

def test_archived_model_rejected(
    fake_db,
    mock_model_lookup,
):

    mock_model_lookup.status = "archived"

    with pytest.raises(
        ValueError,
        match="Only trained models",
    ):

        predict_with_model(
            db=fake_db,
            model_id="model-test-001",
            records=[{"age": 25, "income": 25000}],
        )


def test_missing_feature_column(
    fake_db,
    mock_model_lookup,
):

    with pytest.raises(
        ValueError,
        match="Missing required features",
    ):

        predict_with_model(
            db=fake_db,
            model_id="model-test-001",
            records=[{"age": 25}],
        )


def test_unexpected_feature_column(
    fake_db,
    mock_model_lookup,
):

    with pytest.raises(
        ValueError,
        match="Unexpected features",
    ):

        predict_with_model(
            db=fake_db,
            model_id="model-test-001",
            records=[
                {
                    "age": 25,
                    "income": 25000,
                    "extra_column": 10,
                }
            ],
        )


def test_empty_records_rejected(fake_db):

    with pytest.raises(
        ValueError,
        match="cannot be empty",
    ):

        predict_with_model(
            db=fake_db,
            model_id="model-test-001",
            records=[],
        )


def test_missing_artifact_rejected(
    fake_db,
    mock_model_lookup,
    monkeypatch,
    tmp_path,
):

    empty_root = tmp_path / "empty_root"

    monkeypatch.setattr(
        prediction_service,
        "PROJECT_ROOT",
        empty_root,
    )

    with pytest.raises(
        ValueError,
        match="artifact file is missing",
    ):

        predict_with_model(
            db=fake_db,
            model_id="model-test-001",
            records=[
                {"age": 25, "income": 25000}
            ],
        )


def test_missing_artifact_path_rejected(
    fake_db,
    mock_model_lookup,
):

    mock_model_lookup.artifact_path = None

    with pytest.raises(
        ValueError,
        match="artifact path is missing",
    ):

        predict_with_model(
            db=fake_db,
            model_id="model-test-001",
            records=[
                {"age": 25, "income": 25000}
            ],
        )


def test_invalid_artifact_path_rejected(
    fake_db,
    mock_model_lookup,
):

    mock_model_lookup.artifact_path = "../../outside/model.joblib"

    with pytest.raises(
        ValueError,
        match="outside model storage",
    ):

        predict_with_model(
            db=fake_db,
            model_id="model-test-001",
            records=[
                {"age": 25, "income": 25000}
            ],
        )