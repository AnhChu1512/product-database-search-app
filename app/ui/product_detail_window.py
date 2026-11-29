from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QLabel,
    QMainWindow,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QMessageBox,
    QPushButton,
    QWidget,
    QAbstractItemView,
    QHeaderView
)

from app.search.search_engine import (
    get_product_details,
)

from app.utils.file_opener import (
    open_local_file,
)


class ProductDetailWindow(QMainWindow):
    """
    Window showing all known source records
    for one product.
    """

    def __init__(self, product_id):
        super().__init__()

        self.product_id = product_id

        # Add these BEFORE build_ui() and load_product()
        self.expanded_rows = set()
        self.full_descriptions = {}
        self.short_descriptions = {}

        self.setWindowTitle(
            "Product Details"
        )

        self.resize(
            1200,
            700
        )

        self.build_ui()
        self.load_product()

    def build_ui(self):
        """
        Build the product-details interface.
        """

        central_widget = QWidget()

        self.setCentralWidget(
            central_widget
        )

        layout = QVBoxLayout(
            central_widget
        )

        # -----------------------------------------
        # PRODUCT HEADER
        # -----------------------------------------

        self.code_label = QLabel(
            "Product"
        )

        self.code_label.setObjectName(
            "titleLabel"
        )

        layout.addWidget(
            self.code_label
        )

        self.summary_label = QLabel(
            ""
        )

        layout.addWidget(
            self.summary_label
        )

        # -----------------------------------------
        # SOURCE RECORD TABLE
        # -----------------------------------------

        self.records_table = QTableWidget()

        self.records_table.setWordWrap(
            True
        )

        vertical_header = (
            self.records_table
            .verticalHeader()
        )

        vertical_header.setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )

        vertical_header.setDefaultSectionSize(
            32
        )

        vertical_header.setMinimumSectionSize(
            32
        )

        self.records_table.setAlternatingRowColors(
            True
        )

        self.records_table.verticalHeader().setVisible(
            False
        )

        self.records_table.setShowGrid(
            False
        )

        self.records_table.setWordWrap(
            True
        )

        self.records_table.setTextElideMode(
            Qt.TextElideMode.ElideRight
        )

        self.records_table.verticalHeader().setDefaultSectionSize(
            30
        )

        self.records_table.verticalHeader().setMinimumSectionSize(
            30
        )

        self.records_table.setColumnCount(
            12
        )

        self.records_table.setHorizontalHeaderLabels(
            [
                "Name",
                "Description",
                "P/N",
                "OEM",
                "Unit",
                "Supplier",
                "Price",
                "Currency",
                "Origin",
                "Source File",
                "Sheet",
                "Row",
            ]
        )

        header = self.records_table.horizontalHeader()

        header.setStretchLastSection(
            False
        )

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.Interactive
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.Interactive
        )

        for column in range(
            2,
            9
        ):
            header.setSectionResizeMode(
                column,
                QHeaderView.ResizeMode.ResizeToContents
            )

        header.setSectionResizeMode(
            9,
            QHeaderView.ResizeMode.ResizeToContents
        )

        header.setSectionResizeMode(
            10,
            QHeaderView.ResizeMode.ResizeToContents
        )

        header.setSectionResizeMode(
            11,
            QHeaderView.ResizeMode.ResizeToContents
        )

        self.records_table.setColumnWidth(
            0,
            180
        )

        self.records_table.setColumnWidth(
            1,
            420
        )

        self.records_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.records_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.records_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.records_table.horizontalHeader().setStretchLastSection(
            True
        )

        self.records_table.setWordWrap(
            True
        )

        layout.addWidget(
            self.records_table
        )

        self.open_source_button = QPushButton(
            "Open Selected Source File"
        )

        self.open_source_button.setEnabled(
            False
        )

        self.open_source_button.clicked.connect(
            self.open_selected_source_file              
        )

        layout.addWidget(
            self.open_source_button
        )

        self.records_table.cellDoubleClicked.connect(
            self.toggle_row_expansion
        )

        self.records_table.itemSelectionChanged.connect(
            self.source_selection_changed
        )

    def source_selection_changed(self):
        """
        Enable the open-source button when a source
        record is selected.
        """

        selected_rows = (
            self.records_table
            .selectionModel()
            .selectedRows()
        )

        self.open_source_button.setEnabled(
            bool(selected_rows)
        )

    def load_product(self):
        """
        Retrieve all database records for this product
        and display them.
        """

        records = get_product_details(
            self.product_id
        )

        if not records:

            self.code_label.setText(
                "Product not found"
            )

            self.summary_label.setText(
                "No database records were found."
            )

            return

        product_code = records[0][
            "product_code"
        ]

        self.code_label.setText(
            f"Product: {product_code}"
        )

        self.summary_label.setText(
            f"{len(records)} source record(s)"
        )

        self.records_table.setRowCount(
            len(records)
        )

        for row_number, record in enumerate(records):

            # -------------------------------
            # PREPARE VALUES
            # -------------------------------

            name = record.get("name") or ""

            full_description = (
                record.get("description") or ""
            )

            short_description = self.shorten_text(
                            full_description,
                            max_length=120
                        )

            price = record.get("price")
            price_text = "" if price is None else str(price)

            currency = record.get("currency") or ""
            origin = record.get("origin") or ""
            file_name = record.get("file_name") or ""
            sheet_name = record.get("sheet_name") or ""
            row_value = record.get("row_number") or ""

            part_number = (
                record.get(
                    "part_number"
                )
                or ""
            )

            oem = (
                record.get(
                    "oem"
                )
                or ""
            )

            unit = (
                record.get(
                    "unit"
                )
                or ""
            )

            supplier = (
                record.get(
                    "supplier"
                )
                or ""
            )

            # -------------------------------
            # CREATE ITEMS
            # -------------------------------

            name_item = QTableWidgetItem(
                str(name)
            )

            description_item = QTableWidgetItem(
                short_description
            ) 

            # Show the full description on hover
            description_item.setToolTip(
                full_description
            )

            price_item = QTableWidgetItem(
                price_text
            )

            currency_item = QTableWidgetItem(
                str(currency)
            )

            origin_item = QTableWidgetItem(
                str(origin)
            )

            part_number_item = QTableWidgetItem(
                str(part_number)
            )

            oem_item = QTableWidgetItem(
                str(oem)
            )

            unit_item = QTableWidgetItem(
                str(unit)
            )

            supplier_item = QTableWidgetItem(
                str(supplier)
            )

            file_item = QTableWidgetItem(
                str(file_name)
            )

            file_item.setData(
                Qt.ItemDataRole.UserRole,
                record.get(
                    "file_path"
                )
            )

            sheet_item = QTableWidgetItem(
                str(sheet_name)
            )

            row_item = QTableWidgetItem(
                str(row_value)
            )

            # -------------------------------
            # ADD ITEMS TO TABLE
            # -------------------------------

            self.records_table.setItem(
                row_number,
                0,
                name_item
            )

            self.records_table.setItem(
                row_number,
                1,
                description_item
            )

            self.records_table.setItem(
                row_number,
                2,
                part_number_item
            )

            self.records_table.setItem(
                row_number,
                3,
                oem_item
            )

            self.records_table.setItem(
                row_number,
                4,
                unit_item
            )

            self.records_table.setItem(
                row_number,
                5,
                supplier_item
            )

            self.records_table.setItem(
                row_number,
                6,
                price_item
            )

            self.records_table.setItem(
                row_number,
                7,
                currency_item
            )

            self.records_table.setItem(
                row_number,
                8,
                origin_item
            )

            self.records_table.setItem(
                row_number,
                9,
                file_item
            )

            self.records_table.setItem(
                row_number,
                10,
                sheet_item
            )

            self.records_table.setItem(
                row_number,
                11,
                row_item
            )

            # Force compact row height
            self.records_table.setRowHeight(
                row_number,  
                32
            )

            full_description = (
                record.get("description")
                or ""
            )

            self.full_descriptions[
                row_number
            ] = full_description

            self.short_descriptions[
                row_number
            ] = short_description

    def shorten_text(
        self,
        text,
        max_length=100
    ):
        """
        Shorten long text for compact display in the table.
        The full text can still be shown in a tooltip.
        """

        if text is None:
            return ""

        text = str(text).strip()

        if len(text) <= max_length:
            return text

        return text[:max_length - 3] + "..."

    def toggle_row_expansion(
        self,
        row,
        column
    ):
        """
        Double-click a row to expand the full description.
        Double-click again to collapse it.
        """

        description_item = (
            self.records_table.item(
                row,
                1
            )
        )

        if description_item is None:
            return

        # ==========================================
        # COLLAPSE
        # ==========================================

        if row in self.expanded_rows:

            short_description = (
                self.short_descriptions.get(
                    row,
                    ""
                )
            )

            description_item.setText(
                short_description
            )

            self.records_table.setRowHeight(
                row,
                32
            )

            self.expanded_rows.remove(
                row
            )

        # ==========================================
        # EXPAND
        # ==========================================

        else:

            full_description = (
                self.full_descriptions.get(
                    row,
                    ""
                )
            )

            description_item.setText(
                full_description
            )

            # Calculate how tall the row needs to be
            # with the full description wrapped.
            self.records_table.resizeRowToContents(
                row
            )

            self.expanded_rows.add(
                row
            )

    def open_selected_source_file(self):
        """
        Open the Excel workbook belonging to the
        currently selected source record.
        """

        selected_rows = (
            self.records_table
            .selectionModel()
            .selectedRows()
        )

        if not selected_rows:

            QMessageBox.information(
                self,
                "Open Source File",
                "Select a source record first."
            )

            return

        row = selected_rows[
            0
        ].row()

        file_item = (
            self.records_table.item(
                row,
                9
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
                "Source File",
                error_message
            )