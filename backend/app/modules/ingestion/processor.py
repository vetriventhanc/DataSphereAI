from backend.app.modules.ingestion.engines.csv_engine import load_csv
from backend.app.modules.ingestion.engines.excel_engine import load_excel
from backend.app.modules.ingestion.engines.json_engine import load_json


def process_dataset(file_bytes: bytes, extension: str):

    if extension == ".csv":
        df = load_csv(file_bytes)

    elif extension == ".xlsx":
        df = load_excel(file_bytes)

    elif extension == ".json":
        df = load_json(file_bytes)

    else:
        raise ValueError("Unsupported dataset format.")

    return df