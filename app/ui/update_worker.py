from PySide6.QtCore import (
    QObject,
    Signal,
    Slot,
)

from app.services.update_service import (
    run_database_update,
)

from app.utils.logger import (
    get_logger,
)


logger = get_logger()

class UpdateWorker(QObject):

    finished = Signal(dict)
    failed = Signal(str)
    progress = Signal(int, int, str)

    def __init__(
        self,
        folder_path,
        ignore_hidden_sheets=False
    ):
        super().__init__()

        self.folder_path = folder_path

        self.ignore_hidden_sheets = (
            ignore_hidden_sheets
        )

    def report_progress(
        self,
        current,
        total,
        message
    ):
        """
        Forward backend progress information
        to the UI thread.
        """

        self.progress.emit(
            current,
            total,
            message
        )

    @Slot()
    def run(self):
        """
        Execute the database update.
        """

        try:

            summary = run_database_update(
                self.folder_path,
                progress_callback=self.report_progress,
                ignore_hidden_sheets=(
                    self.ignore_hidden_sheets
                )
            )

            self.finished.emit(
                summary
            )

        except Exception as error:

            logger.exception(
                "Database update failed."
            )

            self.failed.emit(
                str(error)
            )