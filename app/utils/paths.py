import os
from pathlib import Path


APP_NAME = "ProductDatabaseApp"


def get_local_app_data_dir():
    """
    Return the application's writable runtime directory.

    Example:
        C:\\Users\\User\\AppData\\Local\\ProductDatabaseApp
    """

    local_app_data = os.environ.get(
        "LOCALAPPDATA"
    )

    if not local_app_data:

        raise RuntimeError(
            "Windows LOCALAPPDATA could not be found."
        )

    app_dir = (
        Path(local_app_data)
        / APP_NAME
    )

    app_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    return app_dir


def get_database_path():
    """
    Return the local SQLite database path.
    """

    return (
        get_local_app_data_dir()
        / "product_database.sqlite3"
    )


def get_settings_path():
    """
    Return the per-user settings file path.
    """

    return (
        get_local_app_data_dir()
        / "settings.json"
    )


def get_log_dir():
    """
    Return the directory used for diagnostic logs.
    """

    log_dir = (
        get_local_app_data_dir()
        / "logs"
    )

    log_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    return log_dir


def get_log_path():
    """
    Return the main diagnostic log file path.
    """

    return (
        get_log_dir()
        / "product_database.log"
    )