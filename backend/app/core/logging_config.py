import logging
from logging.handlers import RotatingFileHandler

from backend.app.core.config import settings


def setup_logging():

    log_directory = settings.STORAGE_PATH / "logs"
    log_directory.mkdir(parents=True, exist_ok=True)

    log_file = log_directory / "datasphere.log"

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8"
    )

    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
        handlers=[file_handler, console_handler],
        force=True
    )

    return logging.getLogger("datasphere")