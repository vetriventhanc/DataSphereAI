from backend.app.core.config import settings


def test_application_name():
    assert settings.APP_NAME == "DataSphere AI"


def test_application_version():
    assert settings.APP_VERSION == "1.0.0"


def test_database_configuration():
    assert settings.DATABASE_HOST == "localhost"
    assert settings.DATABASE_PORT == 5432


def test_storage_paths():
    assert settings.DATASET_PATH.name == "datasets"
    assert settings.MODEL_PATH.name == "models"
    assert settings.REPORT_PATH.name == "reports"