from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class CleaningRequest(BaseModel):
    dataset_id: str = Field(
        ...,
        min_length=1,
        description="Registered dataset ID"
    )

    remove_duplicate_rows: bool = True

    missing_strategy: Literal[
        "none",
        "drop",
        "mean",
        "median",
        "mode",
        "constant"
    ] = "none"

    constant_value: Any = None

    trim_text: bool = True

    standardize_columns: bool = True

    numeric_columns: list[str] = Field(
        default_factory=list
    )

    date_columns: list[str] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_constant_strategy(self):
        if (
            self.missing_strategy == "constant"
            and self.constant_value is None
        ):
            raise ValueError(
                "constant_value is required when "
                "missing_strategy is 'constant'."
            )

        return self


class CleaningResponse(BaseModel):
    success: bool
    message: str
    data: dict[str, Any]