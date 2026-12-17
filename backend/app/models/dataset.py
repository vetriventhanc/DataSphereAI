from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Integer,
    BigInteger,
    DateTime,
    JSON,
    Index
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database.base import Base


class Dataset(Base):

    __tablename__ = "datasets"

    __table_args__ = (
        Index("ix_datasets_filename", "original_filename"),
        Index("ix_datasets_status", "status"),
    )

    # Primary identifier
    dataset_id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True
    )

    # File information
    filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    file_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    file_size: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False
    )

    # Dataset structure
    rows: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False
    )

    columns: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    column_names: Mapped[list] = mapped_column(
        JSON,
        nullable=False
    )

    # Source information
    source: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="local_upload"
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="active"
    )

    file_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False
    )

    # Timestamps
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )