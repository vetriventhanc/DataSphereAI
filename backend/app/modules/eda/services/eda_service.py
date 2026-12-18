from sqlalchemy.orm import Session

from backend.app.modules.ingestion.service import (
    load_dataset_dataframe
)

from backend.app.modules.eda.engines.profiling_engine import (
    profile_dataframe
)

from backend.app.modules.eda.engines.statistics_engine import (
    generate_descriptive_statistics
)

from backend.app.modules.eda.engines.correlation_engine import (
    generate_correlation_analysis
)

from backend.app.modules.eda.engines.outlier_engine import (
    detect_outliers
)


def run_eda(
    dataset_id: str,
    db: Session,
    correlation_method: str = "pearson",
    outlier_method: str = "iqr",
    outlier_threshold: float = 3.0
) -> dict:
    """
    Execute complete exploratory data analysis.

    The original dataset is never modified.
    """

    metadata, df = load_dataset_dataframe(
        dataset_id,
        db
    )

    profiling = profile_dataframe(df)

    statistics = generate_descriptive_statistics(df)

    correlation = generate_correlation_analysis(
        df,
        method=correlation_method
    )

    outliers = detect_outliers(
        df,
        method=outlier_method,
        threshold=outlier_threshold
    )

    return {
        "dataset_id": dataset_id,
        "filename": metadata["original_filename"],
        "profiling": profiling,
        "statistics": statistics,
        "correlation": correlation,
        "outliers": outliers
    }