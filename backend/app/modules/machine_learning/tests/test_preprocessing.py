import numpy as np
import pandas as pd
import pytest

from backend.app.modules.machine_learning.engines.preprocessing_engine import (
    detect_feature_columns,
    prepare_features,
)


@pytest.fixture
def sample_dataframe():
    return pd.DataFrame({
        "age": [20, 30, 40, 50, 60],
        "salary": [20000, 30000, 40000, 50000, 60000],
        "department": [
            "Sales",
            "IT",
            "HR",
            "IT",
            "Sales",
        ],
        "purchased": [0, 1, 0, 1, 1],
    })


def test_detect_feature_columns(sample_dataframe):
    result = detect_feature_columns(sample_dataframe)

    assert "age" in result["numeric_columns"]
    assert "salary" in result["numeric_columns"]
    assert "department" in result["categorical_columns"]


def test_prepare_features_separates_target(sample_dataframe):
    result = prepare_features(
        sample_dataframe,
        target_column="purchased",
    )

    assert "purchased" not in result["X"].columns
    assert result["y"].equals(sample_dataframe["purchased"])
    assert result["target_column"] == "purchased"


def test_preprocessing_pipeline_transforms_data(sample_dataframe):
    result = prepare_features(
        sample_dataframe,
        target_column="purchased",
    )

    transformed = result["preprocessor"].fit_transform(
        result["X"]
    )

    assert transformed.shape[0] == 5
    assert transformed.shape[1] > 2
    assert np.isfinite(transformed).all()


def test_numeric_features_are_scaled(sample_dataframe):
    result = prepare_features(
        sample_dataframe,
        target_column="purchased",
    )

    transformed = result["preprocessor"].fit_transform(
        result["X"]
    )

    numeric_features = transformed[:, :2]

    assert np.allclose(
        numeric_features.mean(axis=0),
        0,
        atol=1e-7,
    )


def test_missing_values_are_imputed():
    df = pd.DataFrame({
        "age": [20, None, 40, 50],
        "department": ["IT", "HR", None, "Sales"],
        "target": [0, 1, 0, 1],
    })

    result = prepare_features(df, target_column="target")

    transformed = result["preprocessor"].fit_transform(
        result["X"]
    )

    assert not np.isnan(transformed).any()


def test_original_dataframe_is_not_modified(sample_dataframe):
    original = sample_dataframe.copy(deep=True)

    prepare_features(
        sample_dataframe,
        target_column="purchased",
    )

    pd.testing.assert_frame_equal(
        sample_dataframe,
        original,
    )


def test_missing_target_column_rejected(sample_dataframe):
    with pytest.raises(ValueError, match="not found"):
        prepare_features(
            sample_dataframe,
            target_column="unknown",
        )


def test_missing_target_values_rejected():
    df = pd.DataFrame({
        "age": [20, 30, 40],
        "target": [0, None, 1],
    })

    with pytest.raises(ValueError, match="missing values"):
        prepare_features(df, target_column="target")


def test_empty_dataframe_rejected():
    df = pd.DataFrame()

    with pytest.raises(ValueError, match="empty"):
        prepare_features(df, target_column="target")


def test_single_column_dataframe_rejected():
    df = pd.DataFrame({
        "target": [0, 1, 0],
    })

    with pytest.raises(ValueError, match="at least one feature"):
        prepare_features(df, target_column="target")