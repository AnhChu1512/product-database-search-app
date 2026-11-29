from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from app.utils.file_opener import (
    open_local_file,
)
from app.search.search_engine import (
    get_unresolved_record_details,
)


class UnresolvedDetailWindow(QMainWindow):

    def __init__(
        self,
        unresolved_id
    ):
        super().__init__()

        self.unresolved_id = (
            unresolved_id
        )

        self.record = None

        self.setWindowTitle(
            "Unresolved Record"
        )

        self.resize(
            750,
            600
        )

        self.build_ui()
        self.load_record()

    def build_ui(self):

        central_widget = QWidget()

        self.setCentralWidget(
            central_widget
        )

        layout = QVBoxLayout(
            central_widget
        )

        layout.setContentsMargins(
            24,
            20,
            24,
            20
        )

        layout.setSpacing(
            10
        )

        # -------------------------------------
        # TITLE
        # -------------------------------------

        self.title_label = QLabel(
            "Unresolved Record"
        )

        self.title_label.setObjectName(
            "titleLabel"
        )

        layout.addWidget(
            self.title_label
        )

        # -------------------------------------
        # EXPLANATION
        # -------------------------------------

        self.warning_label = QLabel(
            "This source record does not have a "
            "recognized product code, so its product "
            "identity has not been confirmed."
        )

        self.warning_label.setWordWrap(
            True
        )

        layout.addWidget(
            self.warning_label
        )

        # -------------------------------------
        # NAME
        # -------------------------------------

        layout.addWidget(
            QLabel("Name")
        )

        self.name_label = QLabel()

        self.name_label.setWordWrap(
            True
        )

        self.name_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        layout.addWidget(
            self.name_label
        )

        # -------------------------------------
        # DESCRIPTION
        # -------------------------------------

        layout.addWidget(
            QLabel("Description")
        )

        self.description_label = QLabel()

        self.description_label.setWordWrap(
            True
        )

        self.description_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        layout.addWidget(
            self.description_label
        )

        self.part_number_label = QLabel()
        self.oem_label = QLabel()
        self.unit_label = QLabel()
        self.supplier_label = QLabel()

        layout.addWidget(
            self.part_number_label
        )

        layout.addWidget(
            self.oem_label
        )

        layout.addWidget(
            self.unit_label
        )

        layout.addWidget(
            self.supplier_label
        )

        # -------------------------------------
        # OTHER FIELDS
        # -------------------------------------

        self.price_label = QLabel()
        self.currency_label = QLabel()
        self.origin_label = QLabel()

        layout.addWidget(
            self.price_label
        )

        layout.addWidget(
            self.currency_label
        )

        layout.addWidget(
            self.origin_label
        )

        # -------------------------------------
        # SOURCE INFORMATION
        # -------------------------------------

        self.source_label = QLabel()
        self.sheet_label = QLabel()
        self.row_label = QLabel()

        layout.addWidget(
            self.source_label
        )

        layout.addWidget(
            self.sheet_label
        )

        layout.addWidget(
            self.row_label
        )

        # -------------------------------------
        # OPEN SOURCE BUTTON
        # We'll connect this in Step 7.2.
        # -------------------------------------

        self.open_source_button = QPushButton(
            "Open Source File"
        )

        self.open_source_button.clicked.connect(
            self.open_source_file
        )

        self.open_source_button.setEnabled(
            False
        )

        layout.addWidget(
            self.open_source_button
        )

        layout.addStretch()

    def load_record(self):

        record = (
            get_unresolved_record_details(
                self.unresolved_id
            )
        )

        if record is None:

            self.title_label.setText(
                "Record not found"
            )

            return

        self.record = record

        self.name_label.setText(
            record.get("name")
            or "—"
        )

        self.description_label.setText(
            record.get("description")
            or "—"
        )

        price = record.get(
            "price"
        )

        self.price_label.setText(
            "Price: "
            + (
                str(price)
                if price is not None
                else "—"
            )
        )

        self.currency_label.setText(
            "Currency: "
            + (
                record.get("currency")
                or "—"
            )
        )

        self.origin_label.setText(
            "Origin: "
            + (
                record.get("origin")
                or "—"
            )
        )

        self.source_label.setText(
            "Source file: "
            + (
                record.get("file_name")
                or "—"
            )
        )

        self.sheet_label.setText(
            "Sheet: "
            + (
                record.get("sheet_name")
                or "—"
            )
        )

        row_number = record.get(
            "row_number"
        )

        self.row_label.setText(
            "Excel row: "
            + (
                str(row_number)
                if row_number is not None
                else "—"
            )
        )

        self.open_source_button.setEnabled(
            bool(
                record.get(
                    "file_path"
                )
            )
        )

        self.part_number_label.setText(
            "P/N: "
            + (
                record.get(
                    "part_number"
                )
                or "—"
            )
        )

        self.oem_label.setText(
            "OEM: "
            + (
                record.get(
                    "oem"
                )
                or "—"
            )
        )

        self.unit_label.setText(
            "Unit: "
            + (
                record.get(
                    "unit"
                )
                or "—"
            )
        )

        self.supplier_label.setText(
            "Supplier: "
            + (
                record.get(
                    "supplier"
                )
                or "—"
            )
        )

    def open_source_file(self):

        if not self.record:
            return

        success, error_message = (
            open_local_file(
                self.record.get(
                    "file_path"
                )
            )
        )

        if not success:

            QMessageBox.warning(
                self,
                "Source File",
                error_message
            )