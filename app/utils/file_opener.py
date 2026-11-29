from pathlib import Path

from PySide6.QtCore import (
    QUrl,
)

from PySide6.QtGui import (
    QDesktopServices,
)


def open_local_file(
    file_path
):
    """
    Open a local file using the operating system's
    default associated application.

    Returns:
        (success, error_message)
    """

    if not file_path:

        return (
            False,
            "No source-file path is available."
        )

    path = Path(
        file_path
    )

    if not path.exists():

        return (
            False,
            (
                "The source file could not be found:\n"
                f"{path}"
            )
        )

    success = (
        QDesktopServices.openUrl(
            QUrl.fromLocalFile(
                str(path)
            )
        )
    )

    if not success:

        return (
            False,
            (
                "The operating system could not "
                "open the source file."
            )
        )

    return (
        True,
        None
    )