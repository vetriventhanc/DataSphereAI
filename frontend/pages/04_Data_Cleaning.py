import streamlit as st
import pandas as pd

from frontend.components.header import render_header

from frontend.services.dataset_service import get_datasets
from frontend.services.api_client import api_client


# --------------------------------------------------
# Page Header
# --------------------------------------------------

render_header(
    "Data Cleaning",
    "Clean, transform and prepare datasets for analysis."
)


# --------------------------------------------------
# Load Available Datasets
# --------------------------------------------------

result = get_datasets()

if not result.get("success"):
    st.error("Unable to connect to the dataset service.")
    st.stop()

datasets = result.get("datasets", [])

if not datasets:
    st.warning("No datasets available. Upload a dataset first.")
    st.stop()


dataset_options = {
    dataset["dataset_id"]: dataset["original_filename"]
    for dataset in datasets
}


# --------------------------------------------------
# Dataset Selection
# --------------------------------------------------

st.subheader("1. Select Dataset")

selected_id = st.selectbox(
    "Choose a dataset",
    options=list(dataset_options.keys()),
    format_func=lambda dataset_id: dataset_options[dataset_id]
)

selected_dataset = next(
    dataset for dataset in datasets
    if dataset["dataset_id"] == selected_id
)

st.info(
    f"Selected: {selected_dataset['original_filename']} | "
    f"{selected_dataset['rows']:,} rows | "
    f"{selected_dataset['columns']} columns"
)


st.divider()


# --------------------------------------------------
# Cleaning Configuration
# --------------------------------------------------

st.subheader("2. Cleaning Operations")

col1, col2 = st.columns(2)

with col1:

    standardize_columns = st.checkbox(
        "Standardize column names",
        value=True,
        help="Convert column names to lowercase snake_case."
    )

    trim_text = st.checkbox(
        "Trim text whitespace",
        value=True,
        help="Remove leading and trailing spaces from text values."
    )

    remove_duplicates = st.checkbox(
        "Remove duplicate rows",
        value=True
    )


with col2:

    missing_strategy = st.selectbox(
        "Missing value strategy",
        options=[
            "none",
            "drop",
            "mean",
            "median",
            "mode",
            "constant"
        ],
        format_func=lambda value: {
            "none": "No changes",
            "drop": "Drop rows with missing values",
            "mean": "Fill with mean",
            "median": "Fill with median",
            "mode": "Fill with mode",
            "constant": "Fill with constant"
        }[value]
    )

    constant_value = None

    if missing_strategy == "constant":

        constant_value = st.text_input(
            "Constant replacement value",
            value="Unknown"
        )


st.divider()


# --------------------------------------------------
# Column Type Conversion
# --------------------------------------------------

st.subheader("3. Column Type Conversion")

numeric_columns = st.multiselect(
    "Convert columns to numeric",
    options=selected_dataset.get("column_names", [])
)

date_columns = st.multiselect(
    "Convert columns to date",
    options=[
        column
        for column in selected_dataset.get("column_names", [])
        if column not in numeric_columns
    ]
)


st.divider()


# --------------------------------------------------
# Execute Cleaning
# --------------------------------------------------

st.subheader("4. Run Cleaning")

if st.button(
    "Run Data Cleaning",
    type="primary",
    width="stretch"
):

    if (
        missing_strategy == "constant"
        and constant_value == ""
    ):
        st.error("Please enter a constant replacement value.")

    else:

        payload = {
            "dataset_id": selected_id,
            "remove_duplicate_rows": remove_duplicates,
            "missing_strategy": missing_strategy,
            "constant_value": constant_value,
            "trim_text": trim_text,
            "standardize_columns": standardize_columns,
            "numeric_columns": numeric_columns,
            "date_columns": date_columns
        }

        with st.spinner("Cleaning dataset..."):

            response = api_client.post(
                "/api/v1/cleaning/run",
                payload
            )

        if not response.get("success"):

            st.error(
                response.get(
                    "error",
                    response.get("detail", "Cleaning failed.")
                )
            )

        else:

            st.session_state["cleaning_result"] = response["data"]
            st.success("Dataset cleaning completed successfully!")


# --------------------------------------------------
# Cleaning Results
# --------------------------------------------------

cleaning_result = st.session_state.get("cleaning_result")

if cleaning_result:

    # Display only results for the selected dataset
    if cleaning_result.get("dataset_id") != selected_id:
        st.info("Run cleaning to view results for this dataset.")
        st.stop()

    st.divider()

    st.subheader("5. Cleaning Summary")

    summary = cleaning_result["summary"]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Original Rows",
        f"{summary['original_rows']:,}"
    )

    col2.metric(
        "Cleaned Rows",
        f"{summary['cleaned_rows']:,}",
        delta=summary["cleaned_rows"] - summary["original_rows"]
    )

    col3.metric(
        "Duplicates Removed",
        summary["duplicates_removed"]
    )

    col4.metric(
        "Missing Values Handled",
        summary["missing_values_handled"]
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Remaining Missing Values",
        summary["remaining_missing_values"]
    )

    col2.metric(
        "Remaining Duplicate Rows",
        summary["remaining_duplicate_rows"]
    )

    st.divider()

    # Column information

    st.subheader("6. Cleaned Column Information")

    columns_df = pd.DataFrame(
        cleaning_result["columns"]
    )

    st.dataframe(
        columns_df,
        width="stretch",
        hide_index=True
    )

    st.divider()

    # Cleaned preview

    st.subheader("7. Cleaned Dataset Preview")

    preview_df = pd.DataFrame(
        cleaning_result["preview"]
    )

    st.dataframe(
        preview_df,
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "Download Cleaned Preview as CSV",
        data=preview_df.to_csv(index=False).encode("utf-8"),
        file_name="cleaned_dataset_preview.csv",
        mime="text/csv"
    )

    st.caption(
        "This preview contains up to 20 records. "
        "The original uploaded dataset remains unchanged."
    )