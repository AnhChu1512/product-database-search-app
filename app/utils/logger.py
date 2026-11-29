import logging

from logging.handlers import (
    RotatingFileHandler,
)

from app.utils.paths import (
    get_log_path,
)


LOG_PATH = get_log_path()


def get_logger():

    logger = logging.getLogger(
        "ProductDatabaseApp"
    )

    if logger.handlers:
        return logger

    logger.setLevel(
        logging.INFO
    )

    file_handler = (
        RotatingFileHandler(
            LOG_PATH,
            maxBytes=5_000_000,
            backupCount=3,
            encoding="utf-8",
        )
    )

    formatter = logging.Formatter(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(message)s"
    )

    file_handler.setFormatter(
        formatter
    )

    logger.addHandler(
        file_handler
    )

    return logger