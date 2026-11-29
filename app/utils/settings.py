import json
from pathlib import Path
import os


from app.utils.paths import (
    get_settings_path,
)

SETTINGS_PATH = get_settings_path()


DEFAULT_SETTINGS = {
    "source_folder": None,
    "last_update": None,
    "ignore_hidden_sheets": False,
}


def load_settings():

    if not SETTINGS_PATH.exists():

        defaults = (
            DEFAULT_SETTINGS.copy()
        )

        save_settings(
            defaults
        )

        return defaults

    try:

        with open(
            SETTINGS_PATH,
            "r",
            encoding="utf-8"
        ) as file:

            settings = json.load(
                file
            )

    except (
        json.JSONDecodeError,
        OSError,
    ):

        settings = (
            DEFAULT_SETTINGS.copy()
        )

        save_settings(
            settings
        )

        return settings

    for key, value in (
        DEFAULT_SETTINGS.items()
    ):

        settings.setdefault(
            key,
            value
        )

    return settings


def save_settings(settings):
    """
    Save application settings atomically.
    """

    SETTINGS_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary_path = (
        SETTINGS_PATH.with_suffix(
            ".tmp"
        )
    )

    with open(
        temporary_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            settings,
            file,
            indent=4,
            ensure_ascii=False
        )

    os.replace(
        temporary_path,
        SETTINGS_PATH
    )


def get_source_folder():
    """
    Return the configured source folder.
    """

    settings = load_settings()

    return settings.get(
        "source_folder"
    )


def set_source_folder(folder_path):
    """
    Save the selected source folder.
    """

    folder_path = Path(
        folder_path
    ).resolve()

    settings = load_settings()

    settings[
        "source_folder"
    ] = str(folder_path)

    save_settings(settings)


def set_last_update(timestamp):
    """
    Store the last successful update time.
    """

    settings = load_settings()

    settings[
        "last_update"
    ] = timestamp

    save_settings(settings)

def get_ignore_hidden_sheets():
    settings = load_settings()

    return bool(
        settings.get(
            "ignore_hidden_sheets",
            False
        )
    )


def set_ignore_hidden_sheets(value):
    settings = load_settings()

    settings[
        "ignore_hidden_sheets"
    ] = bool(value)

    save_settings(
        settings
    )