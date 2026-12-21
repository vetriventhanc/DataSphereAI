from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.trained_model import TrainedModel


def create_model(
    db: Session,
    model_data: dict,
) -> TrainedModel:
    """Create and persist a trained model record."""

    model = TrainedModel(**model_data)

    db.add(model)
    db.commit()
    db.refresh(model)

    return model


def get_model_by_id(
    db: Session,
    model_id: str,
) -> Optional[TrainedModel]:
    """Retrieve a model using its unique ID."""

    statement = select(TrainedModel).where(
        TrainedModel.model_id == model_id
    )

    return db.execute(statement).scalar_one_or_none()


def get_models_by_dataset(
    db: Session,
    dataset_id: str,
) -> list[TrainedModel]:
    """Retrieve all models associated with a dataset."""

    statement = (
        select(TrainedModel)
        .where(TrainedModel.dataset_id == dataset_id)
        .order_by(TrainedModel.created_at.desc())
    )

    return list(db.execute(statement).scalars().all())


def get_all_models(
    db: Session,
    limit: int = 100,
    offset: int = 0,
) -> list[TrainedModel]:
    """Retrieve models with pagination."""

    if limit < 1 or limit > 500:
        raise ValueError("Limit must be between 1 and 500.")

    if offset < 0:
        raise ValueError("Offset cannot be negative.")

    statement = (
        select(TrainedModel)
        .order_by(TrainedModel.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    return list(db.execute(statement).scalars().all())


def update_model_status(
    db: Session,
    model_id: str,
    status: str,
) -> Optional[TrainedModel]:
    """Update the status of an existing model."""

    model = get_model_by_id(db, model_id)

    if model is None:
        return None

    model.status = status

    db.commit()
    db.refresh(model)

    return model


def delete_model(
    db: Session,
    model_id: str,
) -> bool:
    """Delete a model metadata record."""

    model = get_model_by_id(db, model_id)

    if model is None:
        return False

    db.delete(model)
    db.commit()

    return True