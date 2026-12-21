import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.database.base import Base
from backend.app.models.trained_model import TrainedModel

from backend.app.modules.machine_learning.repositories.model_repository import (
    create_model,
    get_model_by_id,
    get_models_by_dataset,
    get_all_models,
    update_model_status,
    delete_model,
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
def model_data():

    return {
        "model_id": "model-test-001",
        "dataset_id": "dataset-test-001",
        "model_name": "Sales Classifier",
        "algorithm": "random_forest",
        "task_type": "classification",
        "target_column": "purchased",
        "feature_columns": ["age", "income"],
        "model_parameters": {"n_estimators": 200},
        "evaluation_metrics": {"accuracy": 0.95},
        "training_rows": 80,
        "testing_rows": 20,
        "accuracy": 0.95,
        "status": "trained",
        "artifact_path": "storage/models/model-test-001.joblib",
    }


def test_create_model(db_session, model_data):

    model = create_model(db_session, model_data)

    assert model.model_id == "model-test-001"
    assert model.algorithm == "random_forest"
    assert model.accuracy == 0.95


def test_get_model_by_id(db_session, model_data):

    create_model(db_session, model_data)

    model = get_model_by_id(
        db_session,
        "model-test-001",
    )

    assert model is not None
    assert model.model_name == "Sales Classifier"


def test_get_missing_model_returns_none(db_session):

    model = get_model_by_id(
        db_session,
        "unknown-model",
    )

    assert model is None


def test_get_models_by_dataset(db_session, model_data):

    create_model(db_session, model_data)

    models = get_models_by_dataset(
        db_session,
        "dataset-test-001",
    )

    assert len(models) == 1
    assert models[0].model_id == "model-test-001"


def test_get_all_models(db_session, model_data):

    create_model(db_session, model_data)

    models = get_all_models(db_session)

    assert len(models) == 1


def test_pagination_validation(db_session):

    with pytest.raises(ValueError):
        get_all_models(db_session, limit=0)

    with pytest.raises(ValueError):
        get_all_models(db_session, limit=501)

    with pytest.raises(ValueError):
        get_all_models(db_session, offset=-1)


def test_update_model_status(db_session, model_data):

    create_model(db_session, model_data)

    updated = update_model_status(
        db_session,
        "model-test-001",
        "archived",
    )

    assert updated is not None
    assert updated.status == "archived"


def test_update_missing_model_returns_none(db_session):

    result = update_model_status(
        db_session,
        "unknown-model",
        "archived",
    )

    assert result is None


def test_delete_model(db_session, model_data):

    create_model(db_session, model_data)

    result = delete_model(
        db_session,
        "model-test-001",
    )

    assert result is True

    assert get_model_by_id(
        db_session,
        "model-test-001",
    ) is None


def test_delete_missing_model_returns_false(db_session):

    result = delete_model(
        db_session,
        "unknown-model",
    )

    assert result is False