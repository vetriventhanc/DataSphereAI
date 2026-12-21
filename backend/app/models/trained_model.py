from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import String, Integer, BigInteger, DateTime, JSON, Float, Index
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database.base import Base


class TrainedModel(Base):
    __tablename__ = "trained_models"

    __table_args__ = (
        Index("ix_trained_models_dataset_id", "dataset_id"),
        Index("ix_trained_models_status", "status"),
    )

    model_id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
    )

    dataset_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
    )

    model_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    algorithm: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    task_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    target_column: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    feature_columns: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
    )

    model_parameters: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    evaluation_metrics: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    training_rows: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    testing_rows: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    accuracy: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="trained",
    )

    artifact_path: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )