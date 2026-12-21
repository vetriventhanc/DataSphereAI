import pandas as pd
import pytest

from backend.app.modules.machine_learning.engines.training_engine import (
    detect_task_type,
    train_model,
)


@pytest.fixture
def classification_data():
    return pd.DataFrame({
        "age": list(range(20, 80)),
        "income": [30000 + i * 1000 for i in range(60)],
        "city": ["Chennai", "Mumbai", "Delhi"] * 20,
        "purchased": [0, 1] * 30,
    })


@pytest.fixture
def regression_data():
    return pd.DataFrame({
        "area": list(range(100, 160)),
        "bedrooms": [2, 3, 4] * 20,
        "location": ["A", "B", "C"] * 20,
        "price": [2000 + i * 500 for i in range(60)],
    })


def test_detect_classification():
    target = pd.Series([0, 1, 0, 1, 0, 1])
    assert detect_task_type(target) == "classification"


def test_detect_regression():
    target = pd.Series(range(20))
    assert detect_task_type(target) == "regression"


def test_random_forest_classification(classification_data):
    result = train_model(
        classification_data,
        target_column="purchased",
        model_type="random_forest",
    )

    assert result["task_type"] == "classification"
    assert result["training_rows"] == 48
    assert result["testing_rows"] == 12
    assert "accuracy" in result["metrics"]
    assert result["model"] is not None


def test_logistic_regression(classification_data):
    result = train_model(
        classification_data,
        target_column="purchased",
        model_type="logistic_regression",
    )

    assert result["task_type"] == "classification"
    assert "accuracy" in result["metrics"]


def test_random_forest_regression(regression_data):
    result = train_model(
        regression_data,
        target_column="price",
        model_type="random_forest",
    )

    assert result["task_type"] == "regression"
    assert "r2_score" in result["metrics"]
    assert "root_mean_squared_error" in result["metrics"]


def test_linear_regression(regression_data):
    result = train_model(
        regression_data,
        target_column="price",
        model_type="linear_regression",
    )

    assert result["task_type"] == "regression"
    assert "mean_absolute_error" in result["metrics"]


def test_missing_target_rejected(classification_data):
    with pytest.raises(ValueError):
        train_model(
            classification_data,
            target_column="unknown",
        )


def test_single_class_target_rejected():
    df = pd.DataFrame({
        "feature": range(20),
        "target": [1] * 20,
    })

    with pytest.raises(ValueError):
        train_model(df, target_column="target")


def test_invalid_test_size(classification_data):
    with pytest.raises(ValueError):
        train_model(
            classification_data,
            target_column="purchased",
            test_size=1.0,
        )


def test_original_dataframe_unchanged(classification_data):
    original = classification_data.copy(deep=True)

    train_model(
        classification_data,
        target_column="purchased",
    )

    pd.testing.assert_frame_equal(classification_data, original)