import streamlit as st


def render_dataset_cards(datasets):

    total_datasets = len(datasets)

    total_rows = sum(
        dataset.get("rows", 0)
        for dataset in datasets
    )

    total_columns = sum(
        dataset.get("columns", 0)
        for dataset in datasets
    )

    total_size = sum(
        dataset.get("file_size", 0)
        for dataset in datasets
    )

    size_mb = total_size / (1024 * 1024)

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Datasets",
        total_datasets
    )

    col2.metric(
        "Total Records",
        f"{total_rows:,}"
    )

    col3.metric(
        "Total Columns",
        f"{total_columns:,}"
    )

    col4.metric(
        "Storage Used",
        f"{size_mb:.2f} MB"
    )