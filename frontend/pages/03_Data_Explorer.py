import streamlit as st
import pandas as pd

from frontend.components.header import render_header

from frontend.services.dataset_service import (
    get_datasets,
    get_dataset_preview,
    get_dataset_details,
    get_dataset_analysis
)


render_header(
    "Dataset Explorer",
    "Explore dataset structure, records, statistics and data quality."
)


# --------------------------------------------------
# Retrieve datasets
# --------------------------------------------------

result = get_datasets()

if not result.get("success"):
    st.error(
        result.get("error", "Unable to connect to the dataset service.")
    )
    st.stop()

datasets = result.get("datasets", [])

if not datasets:
    st.warning("No datasets available. Upload a dataset first.")
    st.stop()


# --------------------------------------------------
# Dataset selection
# --------------------------------------------------

dataset_options = {
    dataset["dataset_id"]: dataset["original_filename"]
    for dataset in datasets
}

selected_id = st.selectbox(
    "Select Dataset",
    options=list(dataset_options.keys()),
    format_func=lambda dataset_id: dataset_options[dataset_id]
)


# --------------------------------------------------
# Dataset metadata
# --------------------------------------------------

details = get_dataset_details(selected_id)

if not details.get("success"):
    st.error("Unable to retrieve dataset information.")
    st.stop()

metadata = details["data"]

st.subheader("Dataset Information")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Rows", f"{metadata['rows']:,}")
col2.metric("Columns", metadata["columns"])
col3.metric("File Type", metadata["file_type"].upper())
col4.metric(
    "File Size",
    f"{metadata['file_size'] / 1024:.2f} KB"
)

st.write("**Columns:**", ", ".join(metadata["column_names"]))

st.divider()


# --------------------------------------------------
# Dataset Preview
# --------------------------------------------------

st.subheader("Dataset Preview")

preview_limit = st.slider(
    "Number of records to display",
    min_value=1,
    max_value=100,
    value=10
)

if st.button("Load Dataset Preview", type="primary"):

    with st.spinner("Loading dataset preview..."):

        preview_result = get_dataset_preview(
            selected_id,
            preview_limit
        )

    if preview_result.get("success"):

        preview = preview_result["data"]["preview"]

        dataframe = pd.DataFrame(preview)

        st.success("Dataset preview loaded successfully.")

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
            preview_result.get("error", "Unable to load preview.")
        )


st.divider()


# --------------------------------------------------
# Full Dataset Analysis
# --------------------------------------------------

st.subheader("Exploratory Data Analysis")

if st.button("Run Full Dataset Analysis", type="primary"):

    with st.spinner("Analyzing the complete dataset..."):

        analysis_result = get_dataset_analysis(selected_id)

    if analysis_result.get("success"):

        st.session_state["dataset_analysis"] = {
            "dataset_id": selected_id,
            "data": analysis_result["data"]
        }

        st.success("Dataset analysis completed successfully.")

    else:

        st.error(
            analysis_result.get("error", "Analysis failed.")
        )


# Display analysis only for the currently selected dataset.

analysis_state = st.session_state.get("dataset_analysis")

if (
    analysis_state
    and analysis_state["dataset_id"] == selected_id
):

    analysis = analysis_state["data"]

    overview = analysis["overview"]

    # --------------------------------------------------
    # Overview metrics
    # --------------------------------------------------

    st.markdown("### Dataset Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Rows",
        f"{overview['total_rows']:,}"
    )

    col2.metric(
        "Total Columns",
        overview["total_columns"]
    )

    col3.metric(
        "Missing Values",
        overview["total_missing_values"]
    )

    col4.metric(
        "Duplicate Rows",
        overview["duplicate_rows"]
    )

    memory_mb = overview["memory_usage_bytes"] / (1024 * 1024)

    st.caption(
        f"Approximate in-memory DataFrame usage: {memory_mb:.3f} MB"
    )

    st.divider()

    # --------------------------------------------------
    # Missing Value Analysis
    # --------------------------------------------------

    st.markdown("### Missing Value Analysis")

    missing_values = analysis["missing_values"]

    missing_df = pd.DataFrame(
        [
            {
                "Column": column,
                "Missing Values": count,
                "Missing Percentage": round(
                    count / overview["total_rows"] * 100,
                    2
                ) if overview["total_rows"] else 0
            }
            for column, count in missing_values.items()
        ]
    )

    st.dataframe(
        missing_df,
        width="stretch",
        hide_index=True
    )

    columns_with_missing = missing_df[
        missing_df["Missing Values"] > 0
    ]

    if not columns_with_missing.empty:

        st.markdown("#### Missing Values by Column")

        chart_data = columns_with_missing.set_index("Column")[
            "Missing Values"
        ]

        st.bar_chart(chart_data)

    else:

        st.success("Excellent! No missing values detected.")

    st.divider()

    # --------------------------------------------------
    # Duplicate Analysis
    # --------------------------------------------------

    st.markdown("### Duplicate Row Analysis")

    duplicate_count = analysis["duplicate_rows"]

    if duplicate_count > 0:

        st.warning(
            f"{duplicate_count} duplicate rows detected."
        )

    else:

        st.success("No duplicate rows detected.")

    st.divider()

    # --------------------------------------------------
    # Column Information
    # --------------------------------------------------

    st.markdown("### Column Information")

    column_information = analysis["column_information"]

    column_df = pd.DataFrame.from_dict(
        column_information,
        orient="index"
    )

    column_df.index.name = "Column Name"

    column_df = column_df.reset_index()

    st.dataframe(
        column_df,
        width="stretch",
        hide_index=True
    )

    st.divider()

    # --------------------------------------------------
    # Numerical Statistics
    # --------------------------------------------------

    st.markdown("### Numerical Statistical Summary")

    numeric_summary = analysis["numeric_summary"]

    if numeric_summary:

        numeric_df = pd.DataFrame.from_dict(
            numeric_summary,
            orient="index"
        )

        numeric_df.index.name = "Numerical Column"

        numeric_df = numeric_df.reset_index()

        st.dataframe(
            numeric_df,
            width="stretch",
            hide_index=True
        )

        numeric_columns = list(numeric_summary.keys())

        selected_numeric_column = st.selectbox(
            "Select numerical column for statistical visualization",
            options=numeric_columns
        )

        selected_stats = numeric_summary[selected_numeric_column]

        chart_metrics = {
            key: selected_stats[key]
            for key in ["mean", "min", "25%", "50%", "75%", "max"]
            if key in selected_stats
        }

        if chart_metrics:

            st.markdown(
                f"#### Statistical Distribution: {selected_numeric_column}"
            )

            st.bar_chart(
                pd.Series(chart_metrics, name="Value")
            )

    else:

        st.info("No numerical columns found.")

    st.divider()

    # --------------------------------------------------
    # Categorical Analysis
    # --------------------------------------------------

    st.markdown("### Categorical Analysis")

    categorical_summary = analysis["categorical_summary"]

    if categorical_summary:

        categorical_df = pd.DataFrame.from_dict(
            categorical_summary,
            orient="index"
        )

        categorical_df.index.name = "Categorical Column"

        categorical_df = categorical_df.reset_index()

        st.dataframe(
            categorical_df,
            width="stretch",
            hide_index=True
        )

        categorical_columns = list(categorical_summary.keys())

        selected_category = st.selectbox(
            "Select categorical column",
            options=categorical_columns
        )

        selected_category_data = categorical_summary[selected_category]

        st.info(
            f"""
            **Column:** {selected_category}

            **Unique Values:** {selected_category_data['unique_values']}

            **Most Frequent Value:** {selected_category_data['most_frequent_value']}

            **Missing Values:** {selected_category_data['missing_values']}
            """
        )

    else:

        st.info("No categorical columns found.")

    st.divider()

    # --------------------------------------------------
    # Date Columns
    # --------------------------------------------------

    st.markdown("### Detected Date Columns")

    date_columns = analysis["date_columns"]

    if date_columns:

        for column in date_columns:
            st.write(f"📅 {column}")

    else:

        st.info("No date columns detected.")

    st.success("Exploratory Data Analysis completed.")

else:

    st.info(
        "Click 'Run Full Dataset Analysis' to generate the complete EDA report."
    )


# --------------------------------------------------
# Footer
# --------------------------------------------------

st.divider()

st.caption(
    "DataSphere AI | Dataset Explorer | Development Version 1.0.0"
)