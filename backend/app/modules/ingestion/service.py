import hashlib
import uuid

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from sqlalchemy.orm import Session

from backend.app.core.config import PROJECT_ROOT

from backend.app.modules.ingestion.processor import process_dataset

from backend.app.modules.ingestion.validators import (
    validate_filename,
    validate_file_size,
    validate_dataframe
)

from backend.app.modules.ingestion.repositories.dataset_repository import (
    create_dataset,
    get_dataset,
    list_datasets
)


DATASET_DIRECTORY = PROJECT_ROOT / "storage" / "datasets"


# --------------------------------------------------
# Dataset Ingestion
# --------------------------------------------------

def ingest_dataset(
    original_filename: str,
    file_bytes: bytes,
    db: Session
):

    validate_file_size(file_bytes)

    extension = validate_filename(original_filename)

    df = process_dataset(file_bytes, extension)

    validate_dataframe(df)

    dataset_id = str(uuid.uuid4())

    stored_filename = f"{dataset_id}{extension}"

    DATASET_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    dataset_path = DATASET_DIRECTORY / stored_filename

    metadata = {
        "dataset_id": dataset_id,
        "filename": stored_filename,
        "original_filename": Path(original_filename).name,
        "file_type": extension.replace(".", ""),
        "file_size": len(file_bytes),
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "column_names": [
            str(column) for column in df.columns
        ],
        "source": "local_upload",
        "status": "active",
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "file_hash": hashlib.sha256(file_bytes).hexdigest()
    }

    try:

        dataset_path.write_bytes(file_bytes)

        return create_dataset(db, metadata)

    except Exception:
        dataset_path.unlink(missing_ok=True)
        raise


# --------------------------------------------------
# Dataset Metadata
# --------------------------------------------------

def get_dataset_metadata(
    dataset_id: str,
    db: Session
):

    return get_dataset(db, dataset_id)


def get_all_datasets(db: Session):

    return list_datasets(db)


# --------------------------------------------------
# Dataset Loading
# --------------------------------------------------

def load_dataset_dataframe(
    dataset_id: str,
    db: Session
):

    metadata = get_dataset(db, dataset_id)

    if metadata is None:
        raise ValueError("Dataset not found.")

    dataset_path = DATASET_DIRECTORY / metadata["filename"]

    if not dataset_path.is_file():
        raise ValueError("Dataset file is missing.")

    df = process_dataset(
        dataset_path.read_bytes(),
        f".{metadata['file_type']}"
    )

    return metadata, df


# --------------------------------------------------
# Dataset Preview
# --------------------------------------------------

def get_dataset_preview(
    dataset_id: str,
    db: Session,
    limit: int = 10
):

    metadata, df = load_dataset_dataframe(
        dataset_id,
        db
    )

    return {
        "dataset_id": dataset_id,
        "rows": metadata["rows"],
        "columns": metadata["columns"],
        "preview": df.head(limit).astype(object).where(
            df.notna(),
            None
        ).to_dict(orient="records")
    }


# --------------------------------------------------
# JSON Serialization Helper
# --------------------------------------------------

def make_json_safe(value):

    if value is None:
        return None

    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, (datetime, pd.Timestamp)):
        return value.isoformat()

    if isinstance(value, (str, int, float, bool)):
        return value

    return str(value)


# --------------------------------------------------
# Date Column Detection
# --------------------------------------------------

def detect_date_columns(df: pd.DataFrame):

    date_columns = []

    for column in df.columns:

        series = df[column]

        if pd.api.types.is_datetime64_any_dtype(series):
            date_columns.append(str(column))
            continue

        if not (
            pd.api.types.is_object_dtype(series)
            or pd.api.types.is_string_dtype(series)
        ):
            continue

        non_null = series.dropna()

        if non_null.empty:
            continue

        try:

            parsed = pd.to_datetime(
                non_null,
                errors="coerce"
            )

            valid_ratio = parsed.notna().mean()

            if valid_ratio >= 0.80:
                date_columns.append(str(column))

        except (ValueError, TypeError):
            continue

    return date_columns


# --------------------------------------------------
# Full Dataset Analysis
# --------------------------------------------------

def analyze_dataset(
    dataset_id: str,
    db: Session
):

    metadata, df = load_dataset_dataframe(
        dataset_id,
        db
    )

    # Basic information

    total_rows = int(df.shape[0])
    total_columns = int(df.shape[1])

    # Missing values

    missing_values = {}

    for column in df.columns:

        missing_values[str(column)] = int(
            df[column].isna().sum()
        )

    total_missing = sum(missing_values.values())

    # Duplicate rows

    duplicate_rows = int(
        df.duplicated().sum()
    )

    # Numerical statistics

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns

    numeric_summary = {}

    if len(numeric_columns) > 0:

        summary = df[numeric_columns].describe()

        for column in summary.columns:

            numeric_summary[str(column)] = {
                str(statistic): make_json_safe(value)
                for statistic, value in summary[column].items()
            }

    # Categorical statistics

    categorical_columns = df.select_dtypes(
        include=["object", "category", "bool"]
    ).columns

    categorical_summary = {}

    for column in categorical_columns:

        series = df[column]

        mode_values = series.mode(dropna=True)

        most_frequent = (
            make_json_safe(mode_values.iloc[0])
            if not mode_values.empty
            else None
        )

        categorical_summary[str(column)] = {
            "unique_values": int(series.nunique()),
            "most_frequent_value": most_frequent,
            "missing_values": int(series.isna().sum())
        }

    # Date detection

    date_columns = detect_date_columns(df)

    # Column information

    column_information = {}

    for column in df.columns:

        series = df[column]

        column_information[str(column)] = {
            "data_type": str(series.dtype),
            "non_null_values": int(series.notna().sum()),
            "missing_values": int(series.isna().sum()),
            "unique_values": int(series.nunique())
        }

    # Final response

    return {
        "dataset_id": dataset_id,
        "filename": metadata["original_filename"],

        "overview": {
            "total_rows": total_rows,
            "total_columns": total_columns,
            "total_missing_values": int(total_missing),
            "duplicate_rows": duplicate_rows,
            "memory_usage_bytes": int(
                df.memory_usage(deep=True).sum()
            )
        },

        "column_information": column_information,

        "missing_values": missing_values,

        "duplicate_rows": duplicate_rows,

        "numeric_summary": numeric_summary,

        "categorical_summary": categorical_summary,

        "date_columns": date_columns
    }

# --------------------------------------------------
# Executive KPI Analysis
# --------------------------------------------------

def calculate_dataset_kpis(
    dataset_id: str,
    db: Session
):
    metadata, df = load_dataset_dataframe(
        dataset_id,
        db
    )

    # Detect common retail columns
    revenue_column = next(
        (
            column for column in df.columns
            if str(column).strip().lower() in [
                "revenue",
                "sales",
                "total_revenue",
                "total_sales"
            ]
        ),
        None
    )

    product_column = next(
        (
            column for column in df.columns
            if str(column).strip().lower() in [
                "product",
                "product_name",
                "item",
                "item_name"
            ]
        ),
        None
    )

    # Total transactions
    total_transactions = int(len(df))

    # Total revenue
    total_revenue = None

    if revenue_column is not None:
        revenue_values = pd.to_numeric(
            df[revenue_column],
            errors="coerce"
        )

        total_revenue = (
            round(float(revenue_values.sum()), 2)
            if revenue_values.notna().any()
            else None
        )

    # Average order value
    average_order_value = None

    if total_revenue is not None and total_transactions > 0:
        average_order_value = round(
            total_revenue / total_transactions,
            2
        )

    # Unique products
    unique_products = None

    if product_column is not None:
        unique_products = int(
            df[product_column].nunique()
        )

    return {
        "dataset_id": dataset_id,
        "dataset_name": metadata["original_filename"],
        "total_transactions": total_transactions,
        "total_revenue": total_revenue,
        "average_order_value": average_order_value,
        "unique_products": unique_products,
        "available_metrics": {
            "revenue": revenue_column is not None,
            "products": product_column is not None
        }
    }

# --------------------------------------------------
# Executive Report Visualizations
# --------------------------------------------------

def get_dataset_visualizations(
    dataset_id: str,
    db: Session
):
    metadata, df = load_dataset_dataframe(
        dataset_id,
        db
    )

    # --------------------------------------------------
    # Column Detection
    # --------------------------------------------------

    def find_column(candidates):
        return next(
            (
                column for column in df.columns
                if str(column).strip().lower() in candidates
            ),
            None
        )

    revenue_column = find_column({
        "revenue",
        "sales",
        "total_revenue",
        "total_sales"
    })

    product_column = find_column({
        "product",
        "product_name",
        "item",
        "item_name"
    })

    category_column = find_column({
        "category",
        "product_category",
        "department"
    })

    date_columns = detect_date_columns(df)

    date_column = (
        date_columns[0]
        if date_columns
        else None
    )

    # --------------------------------------------------
    # Prepare Result
    # --------------------------------------------------

    result = {
        "dataset_id": dataset_id,

        "revenue_distribution": [],
        "top_products": [],
        "category_performance": [],
        "daily_revenue": [],

        "category_revenue": [],
        "top_products_by_revenue": [],
        "category_revenue_contribution": [],
        "product_performance": [],

        "available_charts": {
            "revenue_distribution": False,
            "top_products": False,
            "category_performance": False,
            "daily_revenue": False,

            "category_revenue": False,
            "top_products_by_revenue": False,
            "category_revenue_contribution": False,
            "product_performance": False
        }
    }

    # --------------------------------------------------
    # Prepare Revenue Data
    # --------------------------------------------------

    if revenue_column is not None:

        working_df = df.copy()

        working_df["_revenue"] = pd.to_numeric(
            working_df[revenue_column],
            errors="coerce"
        )

        # --------------------------------------------------
        # Revenue Distribution
        # --------------------------------------------------

        revenue = working_df["_revenue"].dropna()

        if not revenue.empty:

            bins = min(
                10,
                max(1, revenue.nunique())
            )

            histogram = revenue.value_counts(
                bins=bins,
                sort=False
            )

            result["revenue_distribution"] = [
                {
                    "range": str(interval),
                    "count": int(count)
                }
                for interval, count in histogram.items()
            ]

            result["available_charts"][
                "revenue_distribution"
            ] = True

        # --------------------------------------------------
        # Category-wise Revenue
        # --------------------------------------------------

        if category_column is not None:

            category_data = working_df[
                [category_column, "_revenue"]
            ].dropna()

            if not category_data.empty:

                category_summary = (
                    category_data
                    .groupby(category_column)
                    .agg(
                        total_revenue=("_revenue", "sum"),
                        transactions=("_revenue", "size")
                    )
                    .sort_values(
                        "total_revenue",
                        ascending=False
                    )
                )

                total_revenue = float(
                    category_summary["total_revenue"].sum()
                )

                result["category_revenue"] = [
                    {
                        "category": str(category),
                        "total_revenue": round(
                            float(row["total_revenue"]),
                            2
                        ),
                        "transactions": int(
                            row["transactions"]
                        ),
                        "revenue_contribution": round(
                            (
                                float(row["total_revenue"])
                                / total_revenue * 100
                            ) if total_revenue != 0 else 0,
                            2
                        )
                    }
                    for category, row in category_summary.iterrows()
                ]

                result["available_charts"][
                    "category_revenue"
                ] = True

                # Category revenue contribution
                result["category_revenue_contribution"] = [
                    {
                        "category": item["category"],
                        "revenue_contribution": item[
                            "revenue_contribution"
                        ]
                    }
                    for item in result["category_revenue"]
                ]

                result["available_charts"][
                    "category_revenue_contribution"
                ] = True

        # --------------------------------------------------
        # Product Revenue Ranking
        # --------------------------------------------------

        if product_column is not None:

            product_data = working_df[
                [product_column, "_revenue"]
            ].dropna()

            if not product_data.empty:

                product_summary = (
                    product_data
                    .groupby(product_column)
                    .agg(
                        total_revenue=("_revenue", "sum"),
                        orders=("_revenue", "size"),
                        average_revenue=("_revenue", "mean")
                    )
                    .sort_values(
                        "total_revenue",
                        ascending=False
                    )
                )

                result["top_products_by_revenue"] = [
                    {
                        "product": str(product),
                        "total_revenue": round(
                            float(row["total_revenue"]),
                            2
                        ),
                        "orders": int(row["orders"]),
                        "average_revenue": round(
                            float(row["average_revenue"]),
                            2
                        )
                    }
                    for product, row in (
                        product_summary.head(10).iterrows()
                    )
                ]

                result["available_charts"][
                    "top_products_by_revenue"
                ] = True

                # Product performance comparison
                result["product_performance"] = [
                    {
                        "product": str(product),
                        "orders": int(row["orders"]),
                        "total_revenue": round(
                            float(row["total_revenue"]),
                            2
                        ),
                        "average_revenue": round(
                            float(row["average_revenue"]),
                            2
                        )
                    }
                    for product, row in product_summary.iterrows()
                ]

                result["available_charts"][
                    "product_performance"
                ] = True

        # --------------------------------------------------
        # Daily Revenue Trend
        # --------------------------------------------------

        if date_column is not None:

            dates = pd.to_datetime(
                working_df[date_column],
                errors="coerce"
            )

            daily_data = pd.DataFrame({
                "date": dates,
                "revenue": working_df["_revenue"]
            }).dropna()

            if not daily_data.empty:

                daily_summary = (
                    daily_data
                    .groupby(
                        daily_data["date"].dt.date
                    )["revenue"]
                    .sum()
                    .sort_index()
                )

                result["daily_revenue"] = [
                    {
                        "date": str(date),
                        "revenue": round(
                            float(value),
                            2
                        )
                    }
                    for date, value in daily_summary.items()
                ]

                result["available_charts"][
                    "daily_revenue"
                ] = True

    # --------------------------------------------------
    # Top Products by Transaction Frequency
    # --------------------------------------------------

    if product_column is not None:

        products = (
            df[product_column]
            .dropna()
            .astype(str)
            .value_counts()
            .head(10)
        )

        result["top_products"] = [
            {
                "product": str(product),
                "orders": int(count)
            }
            for product, count in products.items()
        ]

        result["available_charts"][
            "top_products"
        ] = not products.empty

    # --------------------------------------------------
    # Category Transaction Distribution
    # --------------------------------------------------

    if category_column is not None:

        categories = (
            df[category_column]
            .dropna()
            .astype(str)
            .value_counts()
        )

        result["category_performance"] = [
            {
                "category": str(category),
                "transactions": int(count)
            }
            for category, count in categories.items()
        ]

        result["available_charts"][
            "category_performance"
        ] = not categories.empty

    return result


# --------------------------------------------------
# Business Insights Engine
# --------------------------------------------------

def generate_business_insights(
    dataset_id: str,
    db: Session
):
    metadata, df = load_dataset_dataframe(
        dataset_id,
        db
    )

    # --------------------------------------------------
    # Identify Relevant Columns
    # --------------------------------------------------

    def find_column(candidates):
        return next(
            (
                column for column in df.columns
                if str(column).strip().lower() in candidates
            ),
            None
        )

    revenue_column = find_column({
        "revenue",
        "sales",
        "total_revenue",
        "total_sales"
    })

    product_column = find_column({
        "product",
        "product_name",
        "item",
        "item_name"
    })

    category_column = find_column({
        "category",
        "product_category",
        "department"
    })

    # --------------------------------------------------
    # Initialize Response
    # --------------------------------------------------

    result = {
        "dataset_id": dataset_id,
        "dataset_name": metadata["original_filename"],
        "insights": [],
        "summary": {},
        "available_analyses": {
            "revenue_analysis": False,
            "product_analysis": False,
            "category_analysis": False,
            "revenue_anomalies": False
        }
    }

    # --------------------------------------------------
    # Revenue Analysis
    # --------------------------------------------------

    if revenue_column is None:
        return result

    working_df = df.copy()

    working_df["_revenue"] = pd.to_numeric(
        working_df[revenue_column],
        errors="coerce"
    )

    revenue = working_df["_revenue"].dropna()

    if revenue.empty:
        return result

    total_revenue = float(revenue.sum())

    average_revenue = float(revenue.mean())

    median_revenue = float(revenue.median())

    result["summary"].update({
        "total_revenue": round(total_revenue, 2),
        "average_transaction_revenue": round(
            average_revenue, 2
        ),
        "median_transaction_revenue": round(
            median_revenue, 2
        ),
        "total_transactions": int(len(revenue))
    })

    result["available_analyses"]["revenue_analysis"] = True

    # --------------------------------------------------
    # Category Analysis
    # --------------------------------------------------

    if category_column is not None:

        category_data = working_df[
            [category_column, "_revenue"]
        ].dropna()

        if not category_data.empty:

            category_summary = (
                category_data
                .groupby(category_column)
                .agg(
                    total_revenue=("_revenue", "sum"),
                    transactions=("_revenue", "size")
                )
                .sort_values(
                    "total_revenue",
                    ascending=False
                )
            )

            category_records = []

            for category, row in category_summary.iterrows():

                category_revenue = float(
                    row["total_revenue"]
                )

                contribution = (
                    category_revenue / total_revenue * 100
                    if total_revenue != 0
                    else 0
                )

                category_records.append({
                    "category": str(category),
                    "total_revenue": round(
                        category_revenue, 2
                    ),
                    "transactions": int(
                        row["transactions"]
                    ),
                    "revenue_contribution": round(
                        contribution, 2
                    )
                })

            result["summary"]["category_performance"] = (
                category_records
            )

            result["available_analyses"][
                "category_analysis"
            ] = True

            if category_records:

                top_category = category_records[0]

                result["insights"].append({
                    "type": "top_category",
                    "title": "Highest Revenue Category",
                    "finding": (
                        f"{top_category['category']} generated "
                        f"{top_category['total_revenue']:.2f} "
                        f"revenue units, contributing "
                        f"{top_category['revenue_contribution']}% "
                        f"of total revenue."
                    ),
                    "evidence": top_category
                })

                if len(category_records) > 1:

                    second_category = category_records[1]

                    result["insights"].append({
                        "type": "category_comparison",
                        "title": "Category Revenue Comparison",
                        "finding": (
                            f"{top_category['category']} generated "
                            f"more revenue than "
                            f"{second_category['category']}."
                        ),
                        "evidence": {
                            "leading_category": top_category,
                            "second_category": second_category
                        }
                    })

    # --------------------------------------------------
    # Product Analysis
    # --------------------------------------------------

    if product_column is not None:

        product_data = working_df[
            [product_column, "_revenue"]
        ].dropna()

        if not product_data.empty:

            product_summary = (
                product_data
                .groupby(product_column)
                .agg(
                    total_revenue=("_revenue", "sum"),
                    orders=("_revenue", "size"),
                    average_revenue=("_revenue", "mean")
                )
                .sort_values(
                    "total_revenue",
                    ascending=False
                )
            )

            product_records = []

            for product, row in product_summary.iterrows():

                product_records.append({
                    "product": str(product),
                    "total_revenue": round(
                        float(row["total_revenue"]), 2
                    ),
                    "orders": int(row["orders"]),
                    "average_revenue": round(
                        float(row["average_revenue"]), 2
                    )
                })

            result["summary"]["product_performance"] = (
                product_records
            )

            result["available_analyses"][
                "product_analysis"
            ] = True

            if product_records:

                top_product = product_records[0]

                result["insights"].append({
                    "type": "top_product",
                    "title": "Highest Revenue Product",
                    "finding": (
                        f"{top_product['product']} generated "
                        f"{top_product['total_revenue']:.2f} "
                        f"revenue units across "
                        f"{top_product['orders']} transactions."
                    ),
                    "evidence": top_product
                })

                most_ordered = max(
                    product_records,
                    key=lambda item: item["orders"]
                )

                result["insights"].append({
                    "type": "most_ordered_product",
                    "title": "Most Frequently Purchased Product",
                    "finding": (
                        f"{most_ordered['product']} had the highest "
                        f"transaction frequency with "
                        f"{most_ordered['orders']} orders."
                    ),
                    "evidence": most_ordered
                })

    # --------------------------------------------------
    # Transaction Revenue Anomaly Detection
    # --------------------------------------------------

    q1 = float(revenue.quantile(0.25))
    q3 = float(revenue.quantile(0.75))

    iqr = q3 - q1

    lower_bound = q1 - (1.5 * iqr)
    upper_bound = q3 + (1.5 * iqr)

    anomalies = revenue[
        (revenue < lower_bound)
        | (revenue > upper_bound)
    ]

    result["summary"]["revenue_anomalies"] = {
        "method": "IQR",
        "lower_bound": round(lower_bound, 2),
        "upper_bound": round(upper_bound, 2),
        "anomaly_count": int(len(anomalies)),
        "high_value_anomalies": int(
            (anomalies > upper_bound).sum()
        ),
        "low_value_anomalies": int(
            (anomalies < lower_bound).sum()
        ),
        "anomaly_values": [
            round(float(value), 2)
            for value in anomalies.tolist()
        ]
    }

    result["available_analyses"][
        "revenue_anomalies"
    ] = True

    if not anomalies.empty:

        result["insights"].append({
            "type": "revenue_anomaly",
            "title": "Unusual Revenue Transactions",
            "finding": (
                f"{len(anomalies)} transactions fall outside "
                f"the IQR-based revenue thresholds."
            ),
            "evidence": result["summary"][
                "revenue_anomalies"
            ]
        })

    return result