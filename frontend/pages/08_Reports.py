import streamlit as st

from frontend.services.api_client import api_client
from frontend.services.dataset_service import get_datasets
from frontend.services.dataset_context_service import build_dataset_context


# --------------------------------------------------
# Page Configuration
# --------------------------------------------------

st.set_page_config(
    page_title="Business Intelligence Reports | DataSphereAI",
    page_icon="📊",
    layout="wide",
)


# --------------------------------------------------
# Page Header
# --------------------------------------------------

st.title("📊 Business Intelligence Reports")

st.caption(
    "Generate AI-powered executive summaries and "
    "business intelligence reports from your datasets."
)

st.divider()


# --------------------------------------------------
# Session State
# --------------------------------------------------

if "executive_report" not in st.session_state:
    st.session_state["executive_report"] = None

if "executive_report_dataset" not in st.session_state:
    st.session_state["executive_report_dataset"] = None


# --------------------------------------------------
# Dataset Loading
# --------------------------------------------------

@st.cache_data(ttl=30)
def load_datasets():

    response = get_datasets()

    if not response or response.get("success") is not True:
        return []

    return response.get("datasets", [])


datasets = load_datasets()


# --------------------------------------------------
# Report Configuration
# --------------------------------------------------

st.subheader("Executive Summary Generator")

if not datasets:

    st.warning(
        "No datasets found. Upload a dataset before generating reports."
    )

else:

    dataset_options = {
        dataset.get(
            "original_filename",
            dataset.get("filename", "Unnamed dataset"),
        ): dataset.get("dataset_id")
        for dataset in datasets
        if dataset.get("dataset_id")
    }

    if not dataset_options:

        st.error("No valid datasets are available.")

    else:

        selected_filename = st.selectbox(
            "Select Dataset",
            options=list(dataset_options.keys()),
            help="Choose the dataset for your executive summary.",
        )

        selected_dataset_id = dataset_options[selected_filename]

        st.info(
            "The report will use dataset profiling, statistical analysis, "
            "correlation analysis, and outlier detection."
        )

        generate_button = st.button(
            "✨ Generate Executive Summary",
            type="primary",
            use_container_width=True,
        )

        # --------------------------------------------------
        # Generate Report
        # --------------------------------------------------

        if generate_button:

            try:

                with st.spinner(
                    "Analyzing dataset and preparing report..."
                ):

                    # Build complete dataset and EDA context.
                    dataset_context = build_dataset_context(
                        selected_dataset_id
                    )

                    # Ask Gemini to prepare an executive report.
                    question = """
Act as a senior business intelligence analyst.

Prepare a professional Executive Summary for the selected dataset.

Organize the report using these sections:

1. EXECUTIVE OVERVIEW
   - Explain the dataset and its business purpose.
   - Summarize its size and data quality.

2. KEY PERFORMANCE METRICS
   - Highlight important numerical statistics.
   - Include revenue, quantity, and pricing metrics where available.

3. KEY ANALYTICAL FINDINGS
   - Explain important numerical and categorical patterns.
   - Interpret the strongest correlations.
   - Discuss detected outliers.

4. BUSINESS INSIGHTS
   - Identify five important findings.
   - Support each finding with actual statistics.

5. BUSINESS RECOMMENDATIONS
   - Provide five practical recommendations.
   - Connect recommendations to the analytical evidence.

6. DATA QUALITY ASSESSMENT
   - Summarize missing values, duplicates, and data limitations.

Important requirements:
- Use only the supplied dataset and EDA results.
- Never invent statistics or business facts.
- Clearly distinguish correlation from causation.
- Do not claim a category generates the highest revenue unless
  category-level revenue calculations are supplied.
- Explain when information is unavailable.
- Write in professional language suitable for management.
- Use clear headings, bullet points, and readable tables.
"""

                    response = api_client.post(
                        "/api/v1/nlp/ask",
                        {
                            "question": question,
                            "context": dataset_context,
                        },
                    )

                    if (
                        response
                        and response.get("success") is True
                    ):

                        report = response.get("answer", "")

                        st.session_state["executive_report"] = report

                        st.session_state[
                            "executive_report_dataset"
                        ] = selected_filename

                    else:

                        error_message = (
                            response.get("error", "Unknown API error")
                            if response
                            else "No response received from the API."
                        )

                        st.error(
                            f"Report generation failed: {error_message}"
                        )

            except Exception as error:

                st.error(
                    f"Unable to generate report: {error}"
                )


# --------------------------------------------------
# Display Executive Report
# --------------------------------------------------

report = st.session_state.get("executive_report")

if report:

    st.divider()

    st.subheader("📋 Generated Executive Summary")

    st.caption(
        f"Dataset: {st.session_state['executive_report_dataset']}"
    )

    st.markdown(report)

    st.divider()

    # --------------------------------------------------
    # Download Report
    # --------------------------------------------------

    st.subheader("Export Report")

    st.download_button(
        label="⬇️ Download Executive Summary (Markdown)",
        data=report,
        file_name="DataSphereAI_Executive_Summary.md",
        mime="text/markdown",
        use_container_width=True,
    )

    if st.button(
        "🗑️ Clear Generated Report",
        use_container_width=True,
    ):

        st.session_state["executive_report"] = None

        st.session_state["executive_report_dataset"] = None

        st.rerun()


# --------------------------------------------------
# Footer
# --------------------------------------------------

st.divider()

st.caption(
    "DataSphereAI | AI-powered Business Intelligence and Reporting"
)