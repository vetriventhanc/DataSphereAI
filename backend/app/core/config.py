from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):

    # Application
    APP_NAME: str = "DataSphere AI"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = True

    # Backend
    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8000

    # Database
    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: int = 5432
    DATABASE_NAME: str = "datasphere_db"
    DATABASE_USER: str = "postgres"
    DATABASE_PASSWORD: str = ""

    # AI Configuration
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # Security
    SECRET_KEY: str = "development-only-change-this-secret"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Google Gemini
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # Logging
    LOG_LEVEL: str = "INFO"

    # Environment file
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def DATABASE_URL(self) -> str:
        from sqlalchemy.engine import URL

        return URL.create(
            drivername="postgresql+psycopg",
            username=self.DATABASE_USER,
            password=self.DATABASE_PASSWORD,
            host=self.DATABASE_HOST,
            port=self.DATABASE_PORT,
            database=self.DATABASE_NAME
        ).render_as_string(hide_password=False)

    @property
    def STORAGE_PATH(self) -> Path:
        return PROJECT_ROOT / "storage"

    @property
    def DATASET_PATH(self) -> Path:
        return self.STORAGE_PATH / "datasets"

    @property
    def PROCESSED_PATH(self) -> Path:
        return self.STORAGE_PATH / "processed"

    @property
    def MODEL_PATH(self) -> Path:
        return self.STORAGE_PATH / "models"

    @property
    def REPORT_PATH(self) -> Path:
        return self.STORAGE_PATH / "reports"


settings = Settings()