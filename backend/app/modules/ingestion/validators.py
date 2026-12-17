from pathlib import Path


MAX_FILE_SIZE = 100 * 1024 * 1024

SUPPORTED_EXTENSIONS = {
    ".csv",
    ".xlsx",
    ".json"
}


def validate_filename(filename: str) -> str:

    if not filename:
        raise ValueError("Filename is required.")

    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file format: {extension}"
        )

    return extension


def validate_file_size(file_bytes: bytes):

    if not file_bytes:
        raise ValueError("Uploaded file is empty.")

    if len(file_bytes) > MAX_FILE_SIZE:
        raise ValueError(
            "File exceeds the maximum allowed size of 100 MB."
        )


def validate_dataframe(df):

    if df is None or df.empty:
        raise ValueError("Dataset contains no records.")

    if len(df.columns) == 0:
        raise ValueError("Dataset contains no columns.")

    column_names = [str(column).strip() for column in df.columns]

    if any(name == "" for name in column_names):
        raise ValueError(
            "Dataset contains empty column names."
        )