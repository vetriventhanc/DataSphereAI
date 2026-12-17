import streamlit as st
import pandas as pd

from frontend.components.header import render_header

from frontend.services.dataset_service import (
    get_datasets,
    get_dataset_preview,
    get_dataset_details
)


render_header(
    "Dataset Explorer",
    "Inspect dataset structure, metadata and records."
)


# Retrieve datasets

result = get_datasets()


if not result.get("success"):

    st.error("Unable to connect to the dataset service.")

    st.stop()


datasets = result.get("datasets", [])


if not datasets:

    st.warning("No datasets available. Upload a dataset first.")

    st.stop()


# Dataset selection

dataset_options = {
    dataset["dataset_id"]: dataset["original_filename"]
    for dataset in datasets
}


selected_id = st.selectbox(
    "Select Dataset",
    options=list(dataset_options.keys()),
    format_func=lambda dataset_id: dataset_options[dataset_id]
)


# Retrieve metadata

details = get_dataset_details(selected_id)


if not details.get("success"):

    st.error("Unable to retrieve dataset information.")

    st.stop()


metadata = details["data"]


# Dataset information

st.subheader("Dataset Information")


col1, col2, col3, col4 = st.columns(4)


col1.metric(
    "Rows",
    f"{metadata['rows']:,}"
)

col2.metric(
    "Columns",
    metadata["columns"]
)

col3.metric(
    "File Type",
    metadata["file_type"].upper()
)

col4.metric(
    "File Size",
    f"{metadata['file_size'] / 1024:.2f} KB"
)


st.divider()


# Column information

st.subheader("Dataset Columns")

st.write(metadata["column_names"])


st.divider()


# Dataset preview

st.subheader("Dataset Preview")


preview_limit = st.slider(
    "Number of records",
    min_value=1,
    max_value=100,
    value=10
)


if st.button("Load Preview", type="primary"):

    with st.spinner("Loading dataset preview..."):

        preview_result = get_dataset_preview(
            selected_id,
            preview_limit
        )

    if preview_result.get("success"):

        preview = preview_result["data"]["preview"]

        dataframe = pd.DataFrame(preview)

        st.success("Dataset preview loaded.")

        st.dataframe(
            dataframe,
            width="stretch",
            hide_index=True
        )

        st.download_button(
            "Download Preview as CSV",
            data=dataframe.to_csv(index=False).encode("utf-8"),
            file_name="dataset_preview.csv",
            mime="text/csv"
        )

    else:

        st.error(
            preview_result.get(
                "error",
                "Unable to load preview."
            )
        )