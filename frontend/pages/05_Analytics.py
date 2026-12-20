import streamlit as st
import pandas as pd

from frontend.services.dataset_service import get_datasets
from frontend.services.eda_service import run_eda_analysis


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Analytics Studio | DataSphere AI",
    page_icon="📊",
    layout="wide"
)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def format_number(value):
    if value is None:
        return "N/A"

    try:
        return f"{float(value):,.2f}"
    except (ValueError, TypeError):
        return str(value)


def display_dataframe(data, empty_message="No data available."):

    if isinstance(data, dict):
        dataframe = pd.DataFrame(data)

    elif isinstance(data, list):
        dataframe = pd.DataFrame(data)

    else:
        dataframe = pd.DataFrame()

    if dataframe.empty:
        st.info(empty_message)
    else:
        st.dataframe(
            dataframe,
            width="stretch",
            hide_index=True
        )


def get_datasets_list():

    response = get_datasets()

    if not response or not response.get("success"):
        st.error("Unable to retrieve datasets from the backend.")
        return []

    return response.get("datasets", [])


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("📊 Analytics Studio")

st.write(
    "Explore your datasets through profiling, descriptive "
    "statistics, correlation analysis and outlier detection."
)

st.divider()


# --------------------------------------------------
# DATASET SELECTION
# --------------------------------------------------

datasets = get_datasets_list()

if not datasets:

    st.warning("Upload a dataset before starting your analysis.")

    st.stop()


dataset_options = {
    (
        f"{dataset.get('original_filename', 'Unknown')} "
        f"({dataset.get('rows', 0)} rows × "
        f"{dataset.get('columns', 0)} columns)"
    ): dataset["dataset_id"]
    for dataset in datasets
}


selected_dataset_name = st.selectbox(
    "Select Dataset",
    options=list(dataset_options.keys())
)

selected_dataset_id = dataset_options[selected_dataset_name]


# --------------------------------------------------
# ANALYSIS SETTINGS
# --------------------------------------------------

with st.expander("⚙️ Analysis Settings"):

    col1, col2, col3 = st.columns(3)

    with col1:

        correlation_method = st.selectbox(
            "Correlation Method",
            ["pearson", "spearman", "kendall"]
        )

    with col2:

        outlier_method = st.selectbox(
            "Outlier Detection Method",
            ["iqr", "zscore"]
        )

    with col3:

        outlier_threshold = st.number_input(
            "Outlier Threshold",
            min_value=0.1,
            max_value=10.0,
            value=3.0,
            step=0.5
        )


# --------------------------------------------------
# RUN ANALYSIS
# --------------------------------------------------

if st.button(
    "🚀 Run Exploratory Data Analysis",
    type="primary",
    width="stretch"
):

    with st.spinner("Analyzing your dataset..."):

        response = run_eda_analysis(
            dataset_id=selected_dataset_id,
            correlation_method=correlation_method,
            outlier_method=outlier_method,
            outlier_threshold=outlier_threshold
        )

        if response and response.get("success"):

            st.session_state["eda_result"] = response["data"]

            st.session_state["eda_dataset_id"] = selected_dataset_id

            st.success(
                response.get(
                    "message",
                    "Analysis completed successfully."
                )
            )

        else:

            st.session_state.pop("eda_result", None)

            st.error(
                response.get("error", "EDA analysis failed.")
                if response
                else "No response received from the backend."
            )


# --------------------------------------------------
# LOAD ANALYSIS RESULT
# --------------------------------------------------

result = st.session_state.get("eda_result")

if not result:

    st.info(
        "Select a dataset and click 'Run Exploratory Data Analysis' "
        "to generate your report."
    )

    st.stop()


if st.session_state.get("eda_dataset_id") != selected_dataset_id:

    st.info("Run the analysis again for the newly selected dataset.")

    st.stop()


profiling = result.get("profiling", {})

overview = profiling.get("dataset_overview", {})

categories = profiling.get("column_categories", {})

column_profiles = profiling.get("columns", [])

statistics = result.get("statistics", {})

numeric_statistics = statistics.get("numeric_statistics", {})

categorical_statistics = statistics.get("categorical_statistics", {})

correlation = result.get("correlation", {})

correlation_matrix = correlation.get("correlation_matrix", {})

strong_correlations = correlation.get("strong_correlations", [])

outliers = result.get("outliers", {})

outlier_columns = outliers.get("columns", {})


st.divider()


# ==================================================
# SECTION 1 — DATASET OVERVIEW
# ==================================================

st.header("1. Dataset Overview")

st.caption(
    f"Analysis report for: {result.get('filename', 'Unknown dataset')}"
)

metric1, metric2, metric3, metric4 = st.columns(4)

metric1.metric(
    "Total Rows",
    f"{overview.get('total_rows', 0):,}"
)

metric2.metric(
    "Total Columns",
    f"{overview.get('total_columns', 0):,}"
)

metric3.metric(
    "Missing Values",
    f"{overview.get('total_missing_values', 0):,}"
)

metric4.metric(
    "Duplicate Rows",
    f"{overview.get('duplicate_rows', 0):,}"
)


metric5, metric6, metric7 = st.columns(3)

metric5.metric(
    "Total Cells",
    f"{overview.get('total_cells', 0):,}"
)

metric6.metric(
    "Missing Percentage",
    f"{format_number(overview.get('missing_percentage', 0))}%"
)

memory_mb = overview.get("memory_usage_bytes", 0) / (1024 * 1024)

metric7.metric(
    "Memory Usage",
    f"{memory_mb:.3f} MB"
)


# ==================================================
# SECTION 2 — COLUMN CLASSIFICATION
# ==================================================

st.divider()

st.header("2. Column Classification")

category_col1, category_col2, category_col3 = st.columns(3)

category_col1.metric(
    "Numeric Columns",
    len(categories.get("numeric_columns", []))
)

category_col2.metric(
    "Categorical Columns",
    len(categories.get("categorical_columns", []))
)

category_col3.metric(
    "DateTime Columns",
    len(categories.get("datetime_columns", []))
)


with st.expander("View Column Groups"):

    for category_name, columns in categories.items():

        st.write(f"**{category_name.replace('_', ' ').title()}**")

        if columns:
            st.write(", ".join(columns))
        else:
            st.write("None detected")


# ==================================================
# SECTION 3 — DATA QUALITY
# ==================================================

st.divider()

st.header("3. Column-Level Data Quality")

display_dataframe(
    column_profiles,
    "No column profiling information available."
)


# ==================================================
# SECTION 4 — DESCRIPTIVE STATISTICS
# ==================================================

st.divider()

st.header("4. Descriptive Statistics")

st.subheader("Numerical Statistics")

display_dataframe(
    numeric_statistics,
    "No numerical columns available."
)

st.subheader("Categorical Statistics")

display_dataframe(
    categorical_statistics,
    "No categorical columns available."
)


# ==================================================
# SECTION 5 — CORRELATION ANALYSIS
# ==================================================

st.divider()

st.header("5. Correlation Analysis")

st.caption(
    f"Correlation method: {correlation.get('method', 'Unknown').title()}"
)

if correlation_matrix:

    correlation_df = pd.DataFrame(correlation_matrix)

    st.subheader("Correlation Matrix")

    try:

        import plotly.graph_objects as go

        figure = go.Figure(
            data=go.Heatmap(
                z=correlation_df.values,
                x=correlation_df.columns,
                y=correlation_df.index,
                colorscale="RdBu",
                zmin=-1,
                zmax=1,
                text=correlation_df.round(2).values,
                texttemplate="%{text}",
                colorbar={
                    "title": "Correlation"
                }
            )
        )

        figure.update_layout(
            height=500,
            title="Feature Correlation Heatmap",
            xaxis_title="Features",
            yaxis_title="Features"
        )

        st.plotly_chart(
            figure,
            width="stretch"
        )

    except ImportError:

        st.info(
            "Install Plotly to display the interactive heatmap. "
            "The correlation matrix is shown below."
        )

    display_dataframe(correlation_df)

else:

    st.info(
        correlation.get(
            "message",
            "At least two numeric columns are required for correlation analysis."
        )
    )


st.subheader("Strong Correlations")

if strong_correlations:

    display_dataframe(strong_correlations)

else:

    st.info("No strong correlations detected.")


# ==================================================
# SECTION 6 — OUTLIER ANALYSIS
# ==================================================

st.divider()

st.header("6. Outlier Detection")

outlier_metric1, outlier_metric2 = st.columns(2)

outlier_metric1.metric(
    "Total Outliers",
    f"{outliers.get('total_outliers', 0):,}"
)

outlier_metric2.metric(
    "Detection Method",
    outliers.get("method", "Unknown").upper()
)


st.write(
    outliers.get(
        "message",
        "Outlier analysis completed."
    )
)


if isinstance(outlier_columns, dict):

    outlier_dataframe = pd.DataFrame.from_dict(
        outlier_columns,
        orient="index"
    )

    outlier_dataframe.index.name = "Column"

elif isinstance(outlier_columns, list):

    outlier_dataframe = pd.DataFrame(outlier_columns)

else:

    outlier_dataframe = pd.DataFrame()


if not outlier_dataframe.empty:

    display_dataframe(outlier_dataframe)

    if "outlier_count" in outlier_dataframe.columns:

        chart_data = pd.to_numeric(
            outlier_dataframe["outlier_count"],
            errors="coerce"
        ).fillna(0)

        chart_data.index = outlier_dataframe.index

        st.subheader("Outliers by Column")

        st.bar_chart(chart_data)

else:

    st.info("No outlier information available.")


# ==================================================
# SECTION 7 — REPORT SUMMARY
# ==================================================

st.divider()

st.header("7. Analysis Summary")

summary = {
    "Dataset": result.get("filename"),
    "Rows": overview.get("total_rows"),
    "Columns": overview.get("total_columns"),
    "Missing Values": overview.get("total_missing_values"),
    "Duplicate Rows": overview.get("duplicate_rows"),
    "Numeric Columns": len(categories.get("numeric_columns", [])),
    "Categorical Columns": len(categories.get("categorical_columns", [])),
    "Total Outliers": outliers.get("total_outliers"),
    "Correlation Method": correlation.get("method")
}


st.json(summary)


# ==================================================
# SECTION 8 — EXPORT REPORT
# ==================================================

st.divider()

st.header("8. Export Analysis Report")

import json

report_json = json.dumps(
    result,
    indent=4,
    default=str
)

st.download_button(
    label="📥 Download EDA Report (JSON)",
    data=report_json,
    file_name="datasphere_eda_report.json",
    mime="application/json",
    width="stretch"
)


st.success(
    "Exploratory Data Analysis completed successfully."
)