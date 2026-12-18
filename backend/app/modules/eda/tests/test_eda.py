import pandas as pd
import pytest

from backend.app.modules.eda.engines.profiling_engine import (
    profile_dataframe
)

from backend.app.modules.eda.engines.statistics_engine import (
    generate_descriptive_statistics
)

from backend.app.modules.eda.engines.correlation_engine import (
    generate_correlation_analysis
)

from backend.app.modules.eda.engines.outlier_engine import (
    detect_outliers
)


@pytest.fixture
def sample_dataframe():

    return pd.DataFrame({
        "sales": [100, 200, 300, 400, 500],
        "quantity": [1, 2, 3, 4, 5],
        "category": [
            "A", "B", "A", "B", "A"
        ]
    })


def test_dataset_profiling(sample_dataframe):

    result = profile_dataframe(sample_dataframe)

    overview = result["dataset_overview"]

    assert overview["total_rows"] == 5
    assert overview["total_columns"] == 3
    assert overview["total_missing_values"] == 0


def test_profiling_detects_missing_values():

    df = pd.DataFrame({
        "sales": [100, None, 300]
    })

    result = profile_dataframe(df)

    assert result["dataset_overview"]["total_missing_values"] == 1


def test_profiling_detects_duplicate_rows():

    df = pd.DataFrame({
        "sales": [100, 100, 200]
    })

    result = profile_dataframe(df)

    assert result["dataset_overview"]["duplicate_rows"] == 1


def test_descriptive_statistics(sample_dataframe):

    result = generate_descriptive_statistics(sample_dataframe)

    sales = result["numeric_statistics"]["sales"]

    assert sales["mean"] == 300
    assert sales["median"] == 300
    assert sales["minimum"] == 100
    assert sales["maximum"] == 500


def test_categorical_statistics(sample_dataframe):

    result = generate_descriptive_statistics(sample_dataframe)

    category = result["categorical_statistics"]["category"]

    assert category["unique_values"] == 2
    assert category["most_frequent_count"] == 3


def test_pearson_correlation(sample_dataframe):

    result = generate_correlation_analysis(
        sample_dataframe,
        method="pearson"
    )

    assert result["method"] == "pearson"
    assert len(result["correlation_matrix"]) == 2


def test_spearman_correlation(sample_dataframe):

    result = generate_correlation_analysis(
        sample_dataframe,
        method="spearman"
    )

    assert result["method"] == "spearman"


def test_invalid_correlation_method(sample_dataframe):

    with pytest.raises(ValueError):

        generate_correlation_analysis(
            sample_dataframe,
            method="invalid"
        )


def test_iqr_outlier_detection():

    df = pd.DataFrame({
        "sales": [
            100, 110, 105, 115, 108,
            112, 109, 111, 107, 1000
        ]
    })

    result = detect_outliers(
        df,
        method="iqr"
    )

    assert result["total_outliers"] == 2


def test_zscore_outlier_detection():

    df = pd.DataFrame({
        "sales": [
            100, 101, 102, 99, 100,
            101, 98, 102, 100, 1000
        ]
    })

    result = detect_outliers(
        df,
        method="zscore",
        threshold=2
    )

    assert result["total_outliers"] >= 1


def test_invalid_outlier_method(sample_dataframe):

    with pytest.raises(ValueError):

        detect_outliers(
            sample_dataframe,
            method="invalid"
        )


def test_empty_dataframe_rejected():

    df = pd.DataFrame()

    with pytest.raises(ValueError):
        profile_dataframe(df)

    with pytest.raises(ValueError):
        generate_descriptive_statistics(df)


def test_original_dataframe_unchanged(sample_dataframe):

    original = sample_dataframe.copy(deep=True)

    profile_dataframe(sample_dataframe)

    generate_descriptive_statistics(sample_dataframe)

    generate_correlation_analysis(sample_dataframe)

    detect_outliers(sample_dataframe)

    pd.testing.assert_frame_equal(
        sample_dataframe,
        original
    )