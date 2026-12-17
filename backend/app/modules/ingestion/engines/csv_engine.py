import io

import pandas as pd


def load_csv(file_bytes: bytes) -> pd.DataFrame:

    if not file_bytes:
        raise ValueError("CSV file is empty.")

    try:
        df = pd.read_csv(
            io.BytesIO(file_bytes),
            encoding="utf-8-sig"
        )

    except UnicodeDecodeError:
        df = pd.read_csv(
            io.BytesIO(file_bytes),
            encoding="latin-1"
        )

    if df.empty:
        raise ValueError("CSV contains no records.")

    return df