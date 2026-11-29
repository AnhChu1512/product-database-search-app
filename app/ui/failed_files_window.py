from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.importer.folder_indexer import (
    get_failed_files,
)

from app.utils.file_opener import (
    open_local_file,
)


class FailedFilesWindow(QMainWindow):
    """
    Window showing source files whose most recent
    import attempt failed.
    """

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "Failed Source Files"
        )

        self.resize(
            1200,
            600
        )

        self.build_ui()
        self.refresh_failed_files()

    def build_ui(self):

        central_widget = QWidget()

        self.setCentralWidget(
            central_widget
        )

        layout = QVBoxLayout(
            central_widget
        )

        layout.setContentsMargins(
            20,
            20,
            20,
            20
        )

        layout.setSpacing(
            10
        )

        # -----------------------------------------
        # TITLE
        # -----------------------------------------

        title_label = QLabel(
            "Failed Source Files"
        )

        title_label.setObjectName(
            "titleLabel"
        )

        layout.addWidget(
            title_label
        )

        # -----------------------------------------
        # SUMMARY
        # -----------------------------------------

        self.summary_label = QLabel()

        self.summary_label.setWordWrap(
            True
        )

        layout.addWidget(
            self.summary_label
        )

        # -----------------------------------------
        # TABLE
        # -----------------------------------------

        self.failed_table = QTableWidget()

        self.failed_table.setColumnCount(
            5
        )

        self.failed_table.setHorizontalHeaderLabels(
            [
                "File",
                "Error Type",
                "Reason",
                "Last Failure",
                "Path",
            ]
        )

        self.failed_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.failed_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.failed_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.failed_table.setAlternatingRowColors(
            True
        )

        self.failed_table.verticalHeader().setVisible(
            False
        )

        self.failed_table.setShowGrid(
            False
        )

        self.failed_table.setWordWrap(
            False
        )

        # -----------------------------------------
        # COLUMN SIZES
        # -----------------------------------------

        header = (
            self.failed_table
            .horizontalHeader()
        )

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.Interactive
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.Interactive
        )

        header.setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.Stretch
        )

        header.setSectionResizeMode(
            3,
            QHeaderView.ResizeMode.Interactive
        )

        header.setSectionResizeMode(
            4,
            QHeaderView.ResizeMode.Interactive
        )

        self.failed_table.setColumnWidth(
            0,
            220
        )

        self.failed_table.setColumnWidth(
            1,
            150
        )

        self.failed_table.setColumnWidth(
            3,
            160
        )

        self.failed_table.setColumnWidth(
            4,
            300
        )

        layout.addWidget(
            self.failed_table
        )

        # -----------------------------------------
        # BUTTONS
        # -----------------------------------------

        button_layout = QHBoxLayout()

        self.refresh_button = QPushButton(
            "Refresh"
        )

        self.open_file_button = QPushButton(
            "Open Selected File"
        )

        self.open_file_button.setEnabled(
            False
        )

        button_layout.addWidget(
            self.refresh_button
        )

        button_layout.addStretch()

        button_layout.addWidget(
            self.open_file_button
        )

        layout.addLayout(
            button_layout
        )

        # -----------------------------------------
        # EVENTS
        # -----------------------------------------

        self.refresh_button.clicked.connect(
            self.refresh_failed_files
        )

        self.open_file_button.clicked.connect(
            self.open_selected_file
        )

        self.failed_table.itemSelectionChanged.connect(
            self.selection_changed
        )

        self.failed_table.cellDoubleClicked.connect(
            self.open_double_clicked_file
        )

    def refresh_failed_files(self):
        """
        Reload failed-source records from SQLite.
        """

        try:

            failed_files = get_failed_files()

        except Exception as error:

            QMessageBox.critical(
                self,
                "Failed Files",
                (
                    "Failed-source information "
                    "could not be loaded.\n\n"
                    f"{error}"
                )
            )

            return

        records = list(
            failed_files.values()
        )

        records.sort(
            key=lambda record: (
                str(
                    record.get(
                        "file_name",
                        ""
                    )
                ).lower()
            )
        )

        self.failed_table.setRowCount(
            len(records)
        )

        for row_number, record in enumerate(
            records
        ):

            file_name = (
                record.get("file_name")
                or ""
            )

            file_path = (
                record.get("file_path")
                or ""
            )

            error_type = (
                record.get("error_type")
                or ""
            )

            error_message = (
                record.get("error_message")
                or ""
            )

            failed_at = (
                record.get("failed_at")
                or ""
            )

            file_item = QTableWidgetItem(
                str(file_name)
            )

            error_type_item = QTableWidgetItem(
                str(error_type)
            )

            reason_item = QTableWidgetItem(
                str(error_message)
            )

            failed_at_item = QTableWidgetItem(
                str(failed_at)
            )

            path_item = QTableWidgetItem(
                str(file_path)
            )

            # Store the actual source path invisibly
            # so it can be opened later.
            file_item.setData(
                Qt.ItemDataRole.UserRole,
                file_path
            )

            file_item.setToolTip(
                str(file_path)
            )

            reason_item.setToolTip(
                str(error_message)
            )

            path_item.setToolTip(
                str(file_path)
            )

            self.failed_table.setItem(
                row_number,
                0,
                file_item
            )

            self.failed_table.setItem(
                row_number,
                1,
                error_type_item
            )

            self.failed_table.setItem(
                row_number,
                2,
                reason_item
            )

            self.failed_table.setItem(
                row_number,
                3,
                failed_at_item
            )

            self.failed_table.setItem(
                row_number,
                4,
                path_item
            )

        self.summary_label.setText(
            f"{len(records)} failed source file(s)."
        )

        self.open_file_button.setEnabled(
            False
        )

    def selection_changed(self):
        """
        Enable the open button whenever a row
        is selected.
        """

        selected_rows = (
            self.failed_table
            .selectionModel()
            .selectedRows()
        )

        self.open_file_button.setEnabled(
            bool(selected_rows)
        )

    def get_selected_file_path(self):

        selected_rows = (
            self.failed_table
            .selectionModel()
            .selectedRows()
        )

        if not selected_rows:
            return None

        row = selected_rows[
            0
        ].row()

        file_item = (
            self.failed_table.item(
                row,
                0
            )
        )

        if file_item is None:
            return None

        return file_item.data(
            Qt.ItemDataRole.UserRole
        )

    def open_selected_file(self):

        file_path = (
            self.get_selected_file_path()
        )

        if not file_path:

            QMessageBox.information(
                self,
                "Open Failed File",
                "Select a failed file first."
            )

            return

        success, error_message = (
            open_local_file(
                file_path
            )
        )

        if not success:

            QMessageBox.warning(
                self,
                "Open Failed File",
                error_message
            )

    def open_double_clicked_file(
        self,
        row,
        column
    ):

        file_item = (
            self.failed_table.item(
                row,
                0
            )
        )

        if file_item is None:
            return

        file_path = file_item.data(
            Qt.ItemDataRole.UserRole
        )

        success, error_message = (
            open_local_file(
                file_path
            )
        )

        if not success:

            QMessageBox.warning(
                self,
                "Open Failed File",
                error_message
            )