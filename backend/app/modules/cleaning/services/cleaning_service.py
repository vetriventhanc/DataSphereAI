import io
import pandas as pd

from sqlalchemy.orm import Session

from backend.app.modules.ingestion.service import (
    load_dataset_dataframe
)

from backend.app.modules.cleaning.engines.cleaning_engine import (
    clean_dataframe
)


def clean_dataset(
    dataset_id: str,
    db: Session,
    *,
    remove_duplicate_rows: bool = True,
    missing_strategy: str = "none",
    constant_value=None,
    trim_text: bool = True,
    standardize_columns: bool = True,
    numeric_columns: list[str] | None = None,
    date_columns: list[str] | None = None
) -> dict:
    """
    Load a registered dataset and execute the cleaning pipeline.

    The original uploaded dataset is never modified.
    """

    metadata, original_df = load_dataset_dataframe(
        dataset_id,
        db
    )

    cleaned_df, summary = clean_dataframe(
        original_df,
        remove_duplicate_rows=remove_duplicate_rows,
        missing_strategy=missing_strategy,
        constant_value=constant_value,
        trim_text=trim_text,
        standardize_columns=standardize_columns,
        numeric_columns=numeric_columns,
        date_columns=date_columns
    )

    preview_df = cleaned_df.head(20).astype(object).where(
        pd.notna(cleaned_df),
        None
    )

    preview = preview_df.to_dict(
        orient="records"
    )

    columns = [
        {
            "column_name": str(column),
            "data_type": str(cleaned_df[column].dtype),
            "missing_values": int(
                cleaned_df[column].isna().sum()
            ),
            "unique_values": int(
                cleaned_df[column].nunique()
            )
        }
        for column in cleaned_df.columns
    ]

    return {
        "dataset_id": dataset_id,
        "original_filename": metadata["original_filename"],
        "cleaned_rows": int(len(cleaned_df)),
        "cleaned_columns": int(len(cleaned_df.columns)),
        "summary": summary,
        "columns": columns,
        "preview": preview,
        "cleaned_dataframe": cleaned_df
    }


def export_cleaned_dataset(
    dataset_id: str,
    db: Session,
    export_format: str,
    **cleaning_options
) -> tuple[bytes, str, str]:
    """
    Generate the complete cleaned dataset for CSV or Excel export.

    Returns:
        file_bytes, filename, media_type
    """

    result = clean_dataset(
        dataset_id,
        db,
        **cleaning_options
    )

    cleaned_df = result["cleaned_dataframe"]

    original_name = result["original_filename"]

    filename_stem = original_name.rsplit(".", 1)[0]

    if export_format == "csv":

        file_bytes = cleaned_df.to_csv(
            index=False
        ).encode("utf-8-sig")

        filename = f"{filename_stem}_cleaned.csv"

        media_type = "text/csv; charset=utf-8"

    elif export_format == "excel":

        output = io.BytesIO()

        with pd.ExcelWriter(
            output,
            engine="openpyxl"
        ) as writer:

            cleaned_df.to_excel(
                writer,
                index=False,
                sheet_name="Cleaned Data"
            )

            pd.DataFrame(
                [result["summary"]]
            ).to_excel(
                writer,
                index=False,
                sheet_name="Cleaning Summary"
            )

        file_bytes = output.getvalue()

        filename = f"{filename_stem}_cleaned.xlsx"

        media_type = (
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )

    else:

        raise ValueError(
            "Unsupported export format. Use csv or excel."
        )

    return file_bytes, filename, media_type