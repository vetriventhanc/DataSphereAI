import io

import pandas as pd


def load_excel(file_bytes: bytes) -> pd.DataFrame:

    if not file_bytes:
        raise ValueError("Excel file is empty.")

    try:
        df = pd.read_excel(
            io.BytesIO(file_bytes),
            engine="openpyxl"
        )

    except Exception as error:
        raise ValueError(
            f"Unable to read Excel file: {error}"
        ) from error

    if df.empty:
        raise ValueError("Excel file contains no records.")

    return df