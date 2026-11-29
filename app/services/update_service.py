from pathlib import Path

from app.importer.folder_indexer import (
    update_database_from_folder,
)

from app.utils.settings import (
    get_source_folder
)

def run_database_update(
    folder_path=None,
    progress_callback=None,
    ignore_hidden_sheets=False
):
    """
    Main entry point for updating the database.

    The future UI should call this function.
    """

    if folder_path is None:

        folder_path = (
            get_source_folder()
        )

    if not folder_path:

        raise ValueError(
            "No source folder has been configured."
        )

    folder_path = Path(
        folder_path
    )

    if not folder_path.exists():

        raise FileNotFoundError(
            f"Source folder is unavailable:\n"
            f"{folder_path}"
        )

    return update_database_from_folder(
        folder_path,
        progress_callback=progress_callback,
        ignore_hidden_sheets=ignore_hidden_sheets
    )