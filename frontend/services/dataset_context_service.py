import json

from frontend.services.dataset_service import (
    get_dataset_details,
    get_dataset_preview,
    get_dataset_analysis,
)


def build_dataset_context(dataset_id: str) -> str:
    """
    Build structured context from dataset metadata,
    preview records and exploratory data analysis.
    """

    if not dataset_id:
        raise ValueError("Dataset ID is required.")

    # --------------------------------------------------
    # Retrieve Dataset Metadata
    # --------------------------------------------------

    details_response = get_dataset_details(dataset_id)

    if (
        not details_response
        or details_response.get("success") is False
    ):
        raise ValueError(
            "Unable to retrieve dataset metadata."
        )

    metadata = details_response.get(
        "data",
        details_response,
    )

    # --------------------------------------------------
    # Retrieve Dataset Preview
    # --------------------------------------------------

    preview_response = get_dataset_preview(
        dataset_id,
        limit=10,
    )

    if (
        not preview_response
        or preview_response.get("success") is False
    ):
        raise ValueError(
            "Unable to retrieve dataset preview."
        )

    preview_data = preview_response.get(
        "data",
        preview_response,
    )

    preview_records = preview_data.get(
        "preview",
        [],
    )

    # --------------------------------------------------
    # Retrieve Dataset Analysis
    # --------------------------------------------------

    analysis_response = get_dataset_analysis(dataset_id)

    if (
        not analysis_response
        or analysis_response.get("success") is False
    ):
        raise ValueError(
            "Unable to retrieve dataset analysis."
        )

    analysis = analysis_response.get(
        "data",
        analysis_response,
    )

    # --------------------------------------------------
    # Build Structured Context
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

        "dataset_overview": analysis.get(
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

        "numeric_summary": analysis.get(
            "numeric_summary",
            {},
        ),

        "categorical_summary": analysis.get(
            "categorical_summary",
            {},
        ),

        "date_columns": analysis.get(
            "date_columns",
            [],
        ),

        "sample_records": preview_records,
    }

    return (
        "DATASET CONTEXT FOR DATASPHEREAI ASSISTANT\n"
        "Use the following information to answer questions "
        "about the selected dataset.\n\n"
        "Important: Distinguish between actual calculated "
        "statistics and sample records. Do not invent values.\n\n"
        + json.dumps(
            context,
            indent=2,
            ensure_ascii=False,
            default=str,
        )
    )