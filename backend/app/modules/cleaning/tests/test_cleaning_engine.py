import pandas as pd
import pytest

from backend.app.modules.cleaning.engines.cleaning_engine import (
    clean_dataframe,
    clean_column_names,
    trim_text_values,
    remove_duplicates,
    handle_missing_values,
    convert_column_types
)


def test_clean_column_names():

    df = pd.DataFrame({
        "Customer Name": ["Alice"],
        "Order Date": ["2026-01-01"]
    })

    result = clean_column_names(df)

    assert list(result.columns) == [
        "customer_name",
        "order_date"
    ]


def test_trim_text_values():

    df = pd.DataFrame({
        "Name": [" Alice ", " Bob "]
    })

    result = trim_text_values(df)

    assert result["Name"].tolist() == [
        "Alice",
        "Bob"
    ]


def test_remove_duplicates():

    df = pd.DataFrame({
        "Name": ["Alice", "Bob", "Alice"]
    })

    result, removed = remove_duplicates(df)

    assert len(result) == 2
    assert removed == 1


def test_missing_values_mean():

    df = pd.DataFrame({
        "Age": [20, None, 40]
    })

    result, handled = handle_missing_values(
        df,
        strategy="mean"
    )

    assert result["Age"].isna().sum() == 0
    assert result["Age"].iloc[1] == 30
    assert handled == 1


def test_missing_values_median():

    df = pd.DataFrame({
        "Score": [10, None, 30]
    })

    result, handled = handle_missing_values(
        df,
        strategy="median"
    )

    assert result["Score"].iloc[1] == 20
    assert handled == 1


def test_missing_values_mode():

    df = pd.DataFrame({
        "City": ["Chennai", None, "Chennai", "Mumbai"]
    })

    result, handled = handle_missing_values(
        df,
        strategy="mode"
    )

    assert result["City"].isna().sum() == 0
    assert handled == 1


def test_missing_values_constant():

    df = pd.DataFrame({
        "Name": ["Alice", None, "Bob"]
    })

    result, handled = handle_missing_values(
        df,
        strategy="constant",
        constant_value="Unknown"
    )

    assert result["Name"].iloc[1] == "Unknown"
    assert handled == 1


def test_missing_values_drop():

    df = pd.DataFrame({
        "Name": ["Alice", None, "Bob"]
    })

    result, handled = handle_missing_values(
        df,
        strategy="drop"
    )

    assert len(result) == 2
    assert handled == 1


def test_numeric_conversion():

    df = pd.DataFrame({
        "Price": ["100", "200", "300"]
    })

    result = convert_column_types(
        df,
        numeric_columns=["Price"]
    )

    assert str(result["Price"].dtype) == "int64"


def test_date_conversion():

    df = pd.DataFrame({
        "Order Date": [
            "2026-01-01",
            "2026-02-01"
        ]
    })

    result = convert_column_types(
        df,
        date_columns=["Order Date"]
    )

    assert pd.api.types.is_datetime64_any_dtype(
        result["Order Date"]
    )


def test_complete_cleaning_pipeline():

    df = pd.DataFrame({
        "Customer Name": [
            " Alice ",
            "Bob",
            " Alice "
        ],
        "Age": [20, 30, 20]
    })

    result, summary = clean_dataframe(df)

    assert list(result.columns) == [
        "customer_name",
        "age"
    ]

    assert len(result) == 2

    assert summary["duplicates_removed"] == 1

    assert summary["cleaned_rows"] == 2


def test_original_dataframe_is_not_modified():

    df = pd.DataFrame({
        "Customer Name": [" Alice ", "Bob"]
    })

    original = df.copy(deep=True)

    clean_dataframe(df)

    pd.testing.assert_frame_equal(df, original)


def test_empty_dataframe_rejected():

    df = pd.DataFrame()

    with pytest.raises(ValueError):
        clean_dataframe(df)