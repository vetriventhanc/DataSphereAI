import json

from frontend.services.dataset_service import (
    get_dataset_details,
    get_dataset_preview,
    get_dataset_analysis,
)

from frontend.services.eda_service import run_eda_analysis


def _extract_data(response, service_name):
    """Validate an API response and extract its data."""

    if not response or response.get("success") is not True:
        error = (
            response.get("error", "Unknown API error")
            if response
            else "No response received"
        )

        raise ValueError(
            f"{service_name} failed: {error}"
        )

    return response.get("data", response)


def build_dataset_context(dataset_id: str) -> str:
    """
    Build comprehensive AI context using dataset metadata,
    profiling, statistics, correlation and outlier analysis.
    """

    if not dataset_id:
        raise ValueError("Dataset ID is required.")

    # --------------------------------------------------
    # 1. Dataset Metadata
    # --------------------------------------------------

    details_response = get_dataset_details(dataset_id)

    metadata = _extract_data(
        details_response,
        "Dataset metadata retrieval",
    )

    # --------------------------------------------------
    # 2. Dataset Preview
    # --------------------------------------------------

    preview_response = get_dataset_preview(
        dataset_id,
        limit=10,
    )

    preview_data = _extract_data(
        preview_response,
        "Dataset preview retrieval",
    )

    preview_records = preview_data.get(
        "preview",
        [],
    )

    # --------------------------------------------------
    # 3. Dataset Analysis
    # --------------------------------------------------

    analysis_response = get_dataset_analysis(dataset_id)

    analysis = _extract_data(
        analysis_response,
        "Dataset analysis",
    )

    # --------------------------------------------------
    # 4. Exploratory Data Analysis
    # --------------------------------------------------

    eda_response = run_eda_analysis(dataset_id)

    eda_data = _extract_data(
        eda_response,
        "Exploratory data analysis",
    )

    # --------------------------------------------------
    # 5. Organize Context
    # --------------------------------------------------

    context = {
        "dataset_information": {
            "dataset_id": metadata.get("dataset_id"),
            "filename": metadata.get(
                "original_filename",
                metadata.get("filename"),
            ),
            "file_type": metadata.get("file_type"),
            "total_rows": metadata.get("rows"),
            "total_columns": metadata.get("columns"),
            "column_names": metadata.get("column_names", []),
            "status": metadata.get("status"),
        },

        "dataset_quality": analysis.get(
            "overview",
            {},
        ),

        "column_information": analysis.get(
            "column_information",
            {},
        ),

        "missing_values": analysis.get(
            "missing_values",
            {},
        ),

        "duplicate_rows": analysis.get(
            "duplicate_rows",
            0,
        ),

        "date_columns": analysis.get(
            "date_columns",
            [],
        ),

        "eda_profiling": eda_data.get(
            "profiling",
            {},
        ),

        "numerical_statistics": eda_data.get(
            "statistics",
            {},
        ).get(
            "numeric_statistics",
            {},
        ),

        "categorical_statistics": eda_data.get(
            "statistics",
            {},
        ).get(
            "categorical_statistics",
            {},
        ),

        "correlation_analysis": eda_data.get(
            "correlation",
            {},
        ),

        "outlier_analysis": eda_data.get(
            "outliers",
            {},
        ),

        "sample_records": preview_records,
    }

    # --------------------------------------------------
    # 6. Build AI Instructions
    # --------------------------------------------------

    instructions = """
DATASPHEREAI DATASET AND EDA CONTEXT

You are analyzing a dataset using actual results
calculated by the DataSphereAI backend.

Instructions:
1. Use the supplied statistics as the source of truth.
2. Do not invent numerical values or analysis results.
3. Clearly distinguish correlation from causation.
4. Explain outliers as unusual observations, not
   automatically as errors.
5. Base recommendations on the supplied evidence.
6. Use sample records only as examples.
7. If information is unavailable, say so clearly.
8. Present business insights in clear language.
"""

    context_json = json.dumps(
        context,
        indent=2,
        ensure_ascii=False,
        default=str,
    )

    final_context = (
        instructions
        + "\n"
        + context_json
    )

    # NLP API context limit is 15,000 characters.
    if len(final_context) > 14500:
        raise ValueError(
            "Dataset context exceeds the supported size. "
            "Reduce the preview size or context fields."
        )

    return final_context