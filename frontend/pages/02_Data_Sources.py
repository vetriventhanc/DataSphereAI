import streamlit as st

from frontend.components.header import render_header
from frontend.components.dataset_cards import render_dataset_cards
from frontend.components.dataset_table import render_dataset_table
from frontend.components.upload_component import render_upload_component

from frontend.services.dataset_service import get_datasets


render_header(
    "Dataset Management",
    "Upload, search and manage your datasets."
)


# Upload section

with st.expander("Upload New Dataset", expanded=False):

    uploaded = render_upload_component()

    if uploaded:
        st.cache_data.clear()
        st.rerun()


st.divider()


# Load datasets

st.subheader("Dataset Library")

result = get_datasets()


if not result.get("success"):

    st.error(
        result.get(
            "error",
            "Unable to retrieve datasets."
        )
    )

    st.info("Check whether the FastAPI backend is running.")

    st.stop()


datasets = result.get("datasets", [])


# Dataset metrics

render_dataset_cards(datasets)


st.divider()


# Search

search = st.text_input(
    "Search datasets",
    placeholder="Enter dataset filename..."
)


filtered_datasets = [
    dataset
    for dataset in datasets
    if search.lower() in dataset.get(
        "original_filename", ""
    ).lower()
]


# Dataset listing

st.subheader(
    f"Available Datasets ({len(filtered_datasets)})"
)


render_dataset_table(filtered_datasets)


if not datasets:

    st.info(
        "Your dataset library is empty. Upload your first dataset."
    )


if st.button("Refresh Dataset Library"):

    st.rerun()