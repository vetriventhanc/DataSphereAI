class DataSphereException(Exception):
    """Base exception for DataSphere AI."""

    def __init__(
        self,
        message: str,
        code: str = "DATASPHERE_ERROR"
    ):
        self.message = message
        self.code = code

        super().__init__(self.message)


class DatasetException(DataSphereException):
    """Dataset processing errors."""

    def __init__(self, message: str):
        super().__init__(
            message,
            code="DATASET_ERROR"
        )


class ValidationException(DataSphereException):
    """Validation errors."""

    def __init__(self, message: str):
        super().__init__(
            message,
            code="VALIDATION_ERROR"
        )


class ModelException(DataSphereException):
    """Machine learning errors."""

    def __init__(self, message: str):
        super().__init__(
            message,
            code="MODEL_ERROR"
        )