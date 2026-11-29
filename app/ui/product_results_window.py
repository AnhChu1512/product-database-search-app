from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QMainWindow,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.ui.product_detail_window import (
    ProductDetailWindow,
)


class ProductResultsWindow(QMainWindow):
    """
    Window showing the complete resolved-product
    result list for one search.
    """

    def __init__(
        self,
        products,
        search_term="",
        parent=None,
    ):
        super().__init__(
            parent
        )

        self.products = list(
            products
        )

        self.search_term = str(
            search_term
        )

        # Keep references so multiple detail
        # windows can remain open.
        self.detail_windows = []

        self.setWindowTitle(
            "Product Search Results"
        )

        self.resize(
            950,
            650
        )

        self.build_ui()
        self.load_results()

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
            20,
        )

        layout.setSpacing(
            10
        )

        self.title_label = QLabel(
            "Product matches"
        )

        self.title_label.setObjectName(
            "sectionLabel"
        )

        layout.addWidget(
            self.title_label
        )

        self.summary_label = QLabel()

        layout.addWidget(
            self.summary_label
        )

        self.results_table = QTableWidget()

        self.results_table.setColumnCount(
            2
        )

        self.results_table.setHorizontalHeaderLabels(
            [
                "Product Code",
                "Product Name",
            ]
        )

        header = (
            self.results_table
            .horizontalHeader()
        )

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.ResizeToContents
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.Stretch
        )

        self.results_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.results_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.results_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.results_table.setAlternatingRowColors(
            True
        )

        self.results_table.verticalHeader().setVisible(
            False
        )

        self.results_table.setShowGrid(
            False
        )

        self.results_table.cellDoubleClicked.connect(
            self.open_product_details
        )

        layout.addWidget(
            self.results_table
        )

    def load_results(self):

        count = len(
            self.products
        )

        if self.search_term:

            self.summary_label.setText(
                f'{count} product(s) found for '
                f'"{self.search_term}".'
            )

        else:

            self.summary_label.setText(
                f"{count} product(s)."
            )

        self.results_table.setRowCount(
            count
        )

        for row_number, result in enumerate(
            self.products
        ):

            product_code = (
                result.get(
                    "product_code"
                )
                or ""
            )

            display_name = (
                result.get(
                    "display_name"
                )
                or ""
            )

            code_item = QTableWidgetItem(
                str(product_code)
            )

            name_item = QTableWidgetItem(
                str(display_name)
            )

            code_item.setData(
                Qt.ItemDataRole.UserRole,
                result["product_id"]
            )

            self.results_table.setItem(
                row_number,
                0,
                code_item
            )

            self.results_table.setItem(
                row_number,
                1,
                name_item
            )

    def open_product_details(
        self,
        row,
        column,
    ):

        code_item = (
            self.results_table.item(
                row,
                0
            )
        )

        if code_item is None:
            return

        product_id = code_item.data(
            Qt.ItemDataRole.UserRole
        )

        if product_id is None:
            return

        detail_window = (
            ProductDetailWindow(
                product_id
            )
        )

        self.detail_windows.append(
            detail_window
        )

        detail_window.show()