import json

import pandas as pd


def load_json(file_bytes: bytes) -> pd.DataFrame:

    if not file_bytes:
        raise ValueError("JSON file is empty.")

    try:
        data = json.loads(file_bytes.decode("utf-8-sig"))

    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Invalid JSON file.") from error

    if isinstance(data, dict):

        if "data" in data:
            data = data["data"]

        elif "records" in data:
            data = data["records"]

        else:
            data = [data]

    if not isinstance(data, list):
        raise ValueError(
            "JSON must contain an array of records."
        )

    if not data or not all(isinstance(row, dict) for row in data):
        raise ValueError(
            "JSON must contain a non-empty array of objects."
        )

    df = pd.DataFrame(data)

    if df.empty:
        raise ValueError("JSON contains no records.")

    return df