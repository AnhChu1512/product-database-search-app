from PySide6.QtCore import (
    Qt,
    QThread,
    QTimer,
)

from app.ui.failed_files_window import (
    FailedFilesWindow,
)

from app.ui.unresolved_detail_window import (
    UnresolvedDetailWindow,
)

from app.ui.update_worker import (
    UpdateWorker,
)

from app.importer.normalizer import (
    build_alias_lookup,
)

from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QFrame,
    QLineEdit,
    QCheckBox,
    QMainWindow,
    QPushButton,
    QTableWidget,
    QFileDialog,
    QProgressBar,
    QMessageBox,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QSizePolicy,
)

from app.utils.settings import (
    get_source_folder,
    get_ignore_hidden_sheets,
    set_ignore_hidden_sheets,
)

from PySide6.QtWidgets import QHeaderView

from pathlib import Path

from datetime import datetime

from app.search.search_engine import (
    search_all
)

from app.ui.product_detail_window import (
    ProductDetailWindow,
)

from app.ui.product_results_window import (
    ProductResultsWindow,
)

from app.ui.info_contacts_window import (
    InfoContactsWindow,
)

from app.utils.settings import (
    load_settings,
    set_source_folder,
)

class MainWindow(QMainWindow):
    """
    Main window for the Product Database application.
    """

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "Product Database"
        )

        self.resize(
            1100,
            700
        )

        self.show_all_unresolved = False

        self.failed_files_window = None

        self.product_results_window = None

        self.info_contacts_window = None

        self.current_product_results = []

        self.build_ui()
        self.load_app_settings()

        QTimer.singleShot(
            0,
            self.resize_unresolved_columns
        )

    def build_ui(self):
        """
        Create and arrange the interface.
        """

        # ---------------------------------------------
        # MAIN CONTAINER
        # ---------------------------------------------

        central_widget = QWidget()

        self.setCentralWidget(
            central_widget
        )

        main_layout = QVBoxLayout(
            central_widget
        )

        main_layout.setContentsMargins(
            24,
            20,
            24,
            20
        )

        main_layout.setSpacing(
            10
        )

        # ---------------------------------------------
        # HEADER
        # ---------------------------------------------

        header_layout = QHBoxLayout()

        header_layout.setSpacing(
            8
        )

        title_label = QLabel(
            "Product Database"
        )

        title_label.setObjectName(
            "titleLabel"
        )

        self.info_contacts_button = QPushButton(
            "About this project"
        )

        self.info_contacts_button.setObjectName(
            "headerButton"
        )

        header_layout.addWidget(
            title_label
        )

        header_layout.addWidget(
            self.info_contacts_button
        )

        header_layout.addStretch()

        main_layout.addLayout(
            header_layout
        )
        

        # ---------------------------------------------
        # SOURCE FOLDER
        # ---------------------------------------------

        source_label = QLabel(
            "Source folder"
        )

        main_layout.addWidget(
            source_label
        )

        source_layout = QHBoxLayout()

        self.source_folder_input = QLineEdit()

        # The folder should only be changed using
        # the folder picker, not typed manually.
        self.source_folder_input.setReadOnly(
            True
        )

        self.source_folder_input.setPlaceholderText(
            "No source folder selected"
        )

        self.change_folder_button = QPushButton(
            "Change Folder"
        )

        self.failed_files_button = QPushButton(
            "View Failed Files"
        )

        source_layout.addWidget(
            self.source_folder_input
        )

        source_layout.addWidget(
            self.change_folder_button
        )

        source_layout.addWidget(
            self.failed_files_button
        )

        main_layout.addLayout(
            source_layout
        )

        separator = QFrame()

        separator.setFrameShape(
            QFrame.Shape.HLine
        )

        separator.setFrameShadow(
            QFrame.Shadow.Sunken
        )

        main_layout.addWidget(
            separator
        )

        # IGNORE HIDDEN SHEETS #

        self.ignore_hidden_checkbox = QCheckBox(
            "Ignore hidden sheets"
        )

        self.ignore_hidden_checkbox.setChecked(
            get_ignore_hidden_sheets()
        )

        self.ignore_hidden_checkbox.setToolTip(
            "When enabled, hidden and very hidden Excel "
            "worksheets will not be indexed."
        )

        self.ignore_hidden_checkbox.toggled.connect(
            set_ignore_hidden_sheets
        )

        main_layout.addWidget(
            self.ignore_hidden_checkbox
        )

        # ---------------------------------------------
        # SEARCH LABEL
        # ---------------------------------------------

        search_label = QLabel(
            "Search products"
        )

        main_layout.addWidget(
            search_label
        )

        # ---------------------------------------------
        # LAST UPDATE
        # ---------------------------------------------

        self.last_update_label = QLabel(
            "Last completed update: Never"
        )

        main_layout.addWidget(
            self.last_update_label
        )

        # ---------------------------------------------
        # UPDATE BUTTON
        # ---------------------------------------------

        self.update_button = QPushButton(
            "Update Database"
        )

        self.update_button.setObjectName(
            "primaryButton"
        )

        main_layout.addWidget(
            self.update_button
        )

        # ---------------------------------------------
        # UPDATE PROGRESS
        # ---------------------------------------------

        self.update_progress_label = QLabel(
            ""
        )

        self.update_progress_label.setVisible(
            False
        )

        main_layout.addWidget(
            self.update_progress_label
        )


        self.update_progress_bar = QProgressBar()

        self.update_progress_bar.setMinimum(
            0
        )

        self.update_progress_bar.setMaximum(
            100
        )

        self.update_progress_bar.setValue(
            0
        )

        self.update_progress_bar.setVisible(
            False
        )

        main_layout.addWidget(
            self.update_progress_bar
        )

        # ---------------------------------------------
        # SEARCH BAR
        # ---------------------------------------------

        search_layout = QHBoxLayout()

        self.search_input = QLineEdit()

        self.search_button = QPushButton(
            "Search"
        )

        self.search_input.setPlaceholderText(
            "Search product code, P/N, name, description, OEM, supplier, or origin..."
        )

        self.search_input.setToolTip(
            "Multiple words may match different searchable fields "
            "within the same source record. All entered words "
            "must be present."
        )
        
        self.search_input.setClearButtonEnabled(
            True
        )

        self.search_button.setDefault(
            True
        )

        self.search_button.setObjectName(
            "primaryButton"
        )

        search_layout.addWidget(
            self.search_input
        )

        search_layout.addWidget(
            self.search_button
        )

        main_layout.addLayout(
            search_layout
        )

        # ---------------------------------------------
        # STATUS TEXT
        # ---------------------------------------------

        self.status_label = QLabel(
            "Enter a search term."
        )

        main_layout.addWidget(
            self.status_label
        )

        # ---------------------------------------------
        # RESULTS TABLE
        # ---------------------------------------------

        products_header_layout = QHBoxLayout()

        self.products_label = QLabel(
            "Products"
        )

        self.products_label.setObjectName(
            "sectionLabel"
        )

        self.view_all_products_button = QPushButton(
            "View All Products"
        )

        self.view_all_products_button.setVisible(
            False
        )

        self.view_all_products_button.clicked.connect(
            self.open_all_product_results
        )

        products_header_layout.addWidget(
            self.products_label
        )

        products_header_layout.addStretch()

        products_header_layout.addWidget(
            self.view_all_products_button
        )

        main_layout.addLayout(
            products_header_layout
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

        # Select entire rows rather than individual cells.
        self.results_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        # Only allow one result to be selected at once.
        self.results_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        # Prevent the user from editing database values here.
        self.results_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        # The main window only previews the top
        # three resolved product matches.
        product_row_height = 32

        vertical_header = (
            self.results_table
            .verticalHeader()
        )

        vertical_header.setDefaultSectionSize(
            product_row_height
        )

        vertical_header.setMinimumSectionSize(
            product_row_height
        )

        vertical_header.setMaximumSectionSize(
            product_row_height
        )

        # The preview itself contains at most three
        # rows, so scrolling is unnecessary.
        self.results_table.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.results_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        header_height = (
            self.results_table
            .horizontalHeader()
            .sizeHint()
            .height()
        )

        preview_height = (
            header_height
            + product_row_height * 3
            + self.results_table.frameWidth() * 2
            + 2
        )

        self.results_table.setFixedHeight(
            preview_height
        )

        main_layout.addWidget(
            self.results_table
        )

        # =============================================
        # UNRESOLVED RESULTS
        # =============================================

        self.unresolved_label = QLabel(
            "Unresolved records"
        )

        self.unresolved_label.setObjectName(
            "sectionLabel"
        )

        self.unresolved_label.setVisible(
            False
        )

        main_layout.addWidget(
            self.unresolved_label
        )


        self.unresolved_note = QLabel(
            "These source records have no recognized "
            "product code, so their product identity "
            "has not been confirmed."
        )

        self.unresolved_note.setWordWrap(
            True
        )

        self.unresolved_note.setVisible(
            False
        )

        main_layout.addWidget(
            self.unresolved_note
        )

        self.show_all_unresolved_button = QPushButton(
            "Show all unresolved matches"
        )

        self.show_all_unresolved_button.setVisible(False)

        self.show_all_unresolved_button.clicked.connect(
            self.show_all_unresolved_results
        )

        main_layout.addWidget(
            self.show_all_unresolved_button
        )

        self.unresolved_table = QTableWidget()

        self.unresolved_table.setColumnCount(3)

        self.unresolved_table.setHorizontalHeaderLabels(
            [
                "Name",
                "Description",
                "P/N",
            ]
        )

        header = self.unresolved_table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.Fixed
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.Fixed
        )

        header.setSectionResizeMode(
            2,
            QHeaderView.Fixed
        )

        self.unresolved_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        self.unresolved_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.unresolved_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.unresolved_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.unresolved_table.setAlternatingRowColors(
            True
        )

        self.unresolved_table.verticalHeader().setVisible(
            False
        )

        self.unresolved_table.setShowGrid(
            False
        )

        self.unresolved_table.setWordWrap(
            False
        )

        self.unresolved_table.setVisible(
            False
        )

        self.unresolved_table.cellDoubleClicked.connect(
            self.open_unresolved_details
        )

        main_layout.addWidget(
            self.unresolved_table,
            1
        )

        # ---------------------------------------------
        # EMPTY-STATE VERTICAL SPACER
        # ---------------------------------------------

        self.bottom_spacer = QWidget()

        self.bottom_spacer.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )

        main_layout.addWidget(
            self.bottom_spacer,
            1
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

        # ---------------------------------------------
        # CONNECT BUTTONS / EVENTS
        # ---------------------------------------------

        self.search_button.clicked.connect(
            self.run_search
        )

        # Pressing Enter inside the search box
        # performs the same search.
        self.search_input.returnPressed.connect(
            self.run_search
        )

        self.search_input.setFocus()

        self.results_table.cellDoubleClicked.connect(
            self.open_product_details
        )

        self.change_folder_button.clicked.connect(
            self.change_source_folder
        )

        self.update_button.clicked.connect(
            self.start_database_update
        )

        self.failed_files_button.clicked.connect(
            self.open_failed_files_window
        )

        self.info_contacts_button.clicked.connect(
            self.open_info_contacts_window
        )

    def open_info_contacts_window(self):
        """
        Open the application information and
        contact details window.
        """

        if self.info_contacts_window is None:

            self.info_contacts_window = (
                InfoContactsWindow(
                    parent=self
                )
            )

        self.info_contacts_window.show()

        self.info_contacts_window.raise_()

        self.info_contacts_window.activateWindow()

    def clear_search_results(self):
        """
        Clear all displayed search results and hide
        unresolved-result UI elements.
        """

        self.results_table.setRowCount(
            0
        )

        self.current_product_results = []

        self.view_all_products_button.setVisible(
            False
        )

        self.unresolved_table.setRowCount(
            0
        )

        self.unresolved_label.setVisible(
            False
        )

        self.unresolved_note.setVisible(
            False
        )

        self.unresolved_table.setVisible(
            False
        )

        self.show_all_unresolved_button.setVisible(
            False
        )

        self.bottom_spacer.setVisible(
            True
        )

    def run_search(self):
        self.show_all_unresolved = False
        self.execute_search()
        """
        Search the database and display matching products.
        """
    def execute_search(self):

        search_term = (
                    self.search_input
                    .text()
                    .strip()
                )

        # ---------------------------------------------
        # EMPTY SEARCH
        # ---------------------------------------------

        if not search_term:

            self.clear_search_results()

            self.status_label.setText(
                "Enter a search term."
            )

            return

        # ---------------------------------------------
        # RUN DATABASE SEARCH
        # ---------------------------------------------

        try:

            unresolved_limit = (
                None
                if self.show_all_unresolved
                else 100
            )

            search_results = search_all(
                search_term,
                unresolved_limit=unresolved_limit
            )

            products = search_results[
                "products"
            ]

            unresolved = search_results[
                "unresolved"
            ]

        except Exception as error:

            self.clear_search_results()

            self.status_label.setText(
                f"Search failed: {error}"
            )

            return

        # ---------------------------------------------
        # CLEAR OLD RESULTS
        # ---------------------------------------------

        self.clear_search_results()

        # ---------------------------------------------
        # NO RESULTS
        # ---------------------------------------------

        if not products and not unresolved:

            self.status_label.setText(
                f'No matching products or unresolved records '
                f'found for "{search_term}".'
            )

            return

        # ---------------------------------------------
        # ADD RESULTS
        # ---------------------------------------------

        # Keep the complete product result set for
        # the separate full-results window.
        self.current_product_results = list(
            products
        )

        # Only preview the first three products
        # in the main window.
        preview_products = products[:3]

        self.results_table.setRowCount(
            len(preview_products)
        )

        for row_number, result in enumerate(
            preview_products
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

            # Store the internal product_id invisibly.
            # We'll use this later for the product details screen.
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

        if len(products) > 3:

            self.view_all_products_button.setText(
                f"View All Products ({len(products)})"
            )

            self.view_all_products_button.setVisible(
                True
            )

        else:

            self.view_all_products_button.setVisible(
                False
            )

        # =============================================
        # UNRESOLVED RESULTS
        # =============================================

        if unresolved:

            self.bottom_spacer.setVisible(
                False
            )

            self.unresolved_label.setVisible(
                True
            )

            self.unresolved_note.setVisible(
                True
            )

            self.unresolved_table.setVisible(
                True
            )

            QTimer.singleShot(
                0,
                self.resize_unresolved_columns
            )

            self.unresolved_table.setRowCount(
                len(unresolved)
            )

            for row_number, record in enumerate(
                unresolved
            ):

                name = (
                    record.get("name")
                    or ""
                )

                full_description = (
                    record.get("description")
                    or ""
                )

                part_number = (
                    record.get(
                        "part_number"
                    )
                    or ""
                )

                if len(full_description) > 140:

                    display_description = (
                        full_description[:137]
                        + "..."
                    )

                else:

                    display_description = (
                        full_description
                    )

                part_number_item = QTableWidgetItem(
                    str(part_number)
                )

                name_item = QTableWidgetItem(
                    str(name)
                )

                description_item = QTableWidgetItem(
                    display_description
                )

                description_item.setToolTip(
                    full_description
                )

                name_item.setData(
                    Qt.ItemDataRole.UserRole,
                    record["unresolved_id"]
                )

                self.unresolved_table.setItem(
                    row_number,
                    0,
                    name_item
                )

                self.unresolved_table.setItem(
                    row_number,
                    1,
                    description_item
                )

                self.unresolved_table.setItem(
                    row_number,
                    2,
                    part_number_item
                )

        # ---------------------------------------------
        # STATUS
        # ---------------------------------------------

        product_count = len(
            products
        )

        unresolved_count = len(
            unresolved
        )

        unresolved_is_limited = (
            not self.show_all_unresolved
            and unresolved_count >= 100
        )

        if unresolved_is_limited:

            if product_count > 0:

                self.status_label.setText(
                    f"{product_count} product(s) found. "
                    "Showing up to the first 100 "
                    "unresolved matches."
                )

            else:

                self.status_label.setText(
                    "Showing up to the first 100 "
                    "unresolved matches."
                )

        elif (
            product_count > 0
            and unresolved_count > 0
        ):

            self.status_label.setText(
                f"{product_count} product(s) and "
                f"{unresolved_count} unresolved "
                f"record(s) found."
            )

        elif product_count > 0:

            self.status_label.setText(
                f"{product_count} product(s) found."
            )

        elif unresolved_count > 0:

            self.status_label.setText(
                f"{unresolved_count} unresolved "
                f"record(s) found."
            )

        else:

            self.status_label.setText(
                "No matching products or "
                "unresolved records found."
            )

        self.show_all_unresolved_button.setVisible(
            unresolved_is_limited
        )

    def show_all_unresolved_results(self):

        self.show_all_unresolved = True
        self.execute_search()

    def open_all_product_results(self):
        """
        Open a separate window containing every
        resolved product from the current search.
        """

        if not self.current_product_results:
            return

        search_term = (
            self.search_input
            .text()
            .strip()
        )

        self.product_results_window = (
            ProductResultsWindow(
                products=(
                    self.current_product_results
                ),
                search_term=search_term,
            )
        )

        self.product_results_window.show()

        self.product_results_window.raise_()

        self.product_results_window.activateWindow()

    def open_product_details(
        self,
        row,
        column
    ):
        """
        Open the product detail window for the
        selected search result.
        """

        code_item = self.results_table.item(
            row,
            0
        )

        if code_item is None:
            return

        product_id = code_item.data(
            Qt.ItemDataRole.UserRole
        )

        if product_id is None:
            return

        self.detail_window = (
            ProductDetailWindow(
                product_id
            )
        )

        self.detail_window.show()   

    def load_app_settings(self):
        """
        Load saved application settings and display
        them in the interface.
        """

        settings = load_settings()

        # -----------------------------------------
        # SOURCE FOLDER
        # -----------------------------------------

        source_folder = settings.get(
            "source_folder"
        )

        if source_folder:

            self.source_folder_input.setText(
                source_folder
            )

        else:

            self.source_folder_input.clear()

        if source_folder:

            self.source_folder_input.setText(
                source_folder
            )

            if Path(source_folder).exists():

                self.source_folder_input.setToolTip(
                    "Source folder is available."
                )

            else:

                self.source_folder_input.setToolTip(
                    "Source folder is currently unavailable."
                )

        # -----------------------------------------
        # LAST UPDATE
        # -----------------------------------------

        last_update = settings.get(
            "last_update"
        )

        if last_update:

            self.last_update_label.setText(
                f"Last completed update: "
                f"{self.format_timestamp(last_update)}"
            )

        else:

            self.last_update_label.setText(
                "Last completed update: Never"
            )

    def format_timestamp(self, timestamp):
        """
        Convert stored ISO timestamp into a
        user-friendly date/time.
        """

        try:

            parsed = datetime.fromisoformat(
                timestamp
            )

            return parsed.strftime(
                "%d/%m/%Y %H:%M"
            )

        except (TypeError, ValueError):

            return str(timestamp)

    def change_source_folder(self):
        """
        Let the user select the folder containing
        the source Excel files.
        """

        current_folder = (
            self.source_folder_input
            .text()
            .strip()
        )

        selected_folder = (
            QFileDialog.getExistingDirectory(
                self,
                "Select Source Folder",
                current_folder
            )
        )

        # User pressed Cancel.
        if not selected_folder:
            return

        try:

            set_source_folder(
                selected_folder
            )

        except Exception as error:

            QMessageBox.critical(
                self,
                "Folder Error",
                (
                    "The selected source folder "
                    "could not be saved.\n\n"
                    f"{error}"
                )
            )

            return

        self.source_folder_input.setText(
            selected_folder
        )

    def start_database_update(self):
        """
        Start the database update in a background thread.
        """

        source_folder = (
            self.source_folder_input
            .text()
            .strip()
        )

        if not source_folder:

            QMessageBox.warning(
                self,
                "No Source Folder",
                "Please select a source folder first."
            )

            return

        # -----------------------------------------
        # VALIDATE EXCEL FIELD CONFIGURATION
        # -----------------------------------------

        try:

            build_alias_lookup()

        except Exception as error:

            QMessageBox.critical(
                self,
                "Configuration Error",
                (
                    "The Excel field configuration "
                    "is invalid.\n\n"
                    f"{error}\n\n"
                    "The database update was not started."
                )
            )

            return

        # Prevent multiple updates running at once.
        self.update_button.setEnabled(
            False
        )

        self.change_folder_button.setEnabled(
            False
        )

        self.ignore_hidden_checkbox.setEnabled(
            False
        )

        self.update_button.setText(
            "Updating..."
        )

        self.update_progress_label.setText(
            "Scanning source folder..."
        )

        self.update_progress_label.setVisible(
            True
        )

        self.update_progress_bar.setVisible(
            True
        )

        # -----------------------------------------
        # CREATE THREAD
        # -----------------------------------------

        self.update_progress_bar.setRange(
            0,
            0
        )

        self.update_thread = QThread(
            self
        )

        ignore_hidden_sheets = (
            self.ignore_hidden_checkbox
            .isChecked()
        )

        set_ignore_hidden_sheets(
            ignore_hidden_sheets
        )

        folder_path = get_source_folder()

        self.update_worker = UpdateWorker(
            folder_path,
            ignore_hidden_sheets=ignore_hidden_sheets
        )

        self.update_worker.moveToThread(
            self.update_thread
        )

        self.update_worker.finished.connect(
            self.database_update_finished
        )

        self.update_worker.failed.connect(
            self.database_update_failed
        )

        self.update_worker.progress.connect(
            self.database_update_progress
        )

        # -----------------------------------------
        # START WORKER
        # -----------------------------------------

        self.update_thread.started.connect(
            self.update_worker.run
        )   

        # -----------------------------------------
        # CLEANUP
        # -----------------------------------------

        self.update_worker.finished.connect(
            self.update_thread.quit
        )

        self.update_worker.failed.connect(
            self.update_thread.quit
        )

        self.update_thread.finished.connect(
            self.update_worker.deleteLater
        )

        self.update_thread.finished.connect(
            self.update_thread.deleteLater
        )

        self.update_thread.start()

    def database_update_finished(
        self,
        summary
    ):
        """
        Handle a successful database update.
        """

        self.update_button.setEnabled(
            True
        )

        self.change_folder_button.setEnabled(
            True
        )

        self.ignore_hidden_checkbox.setEnabled(
            True
        )

        self.update_button.setText(
            "Update Database"
        )

        self.update_progress_bar.setRange(
            0,
            100
        )

        self.update_progress_bar.setValue(
            100
        )

        self.update_progress_label.setText(
            "Database update complete."
        )

        # Reload last-update timestamp
        self.load_app_settings()

        if self.failed_files_window is not None:

            self.failed_files_window.refresh_failed_files()

        message = (
            "Database update completed.\n\n"
            f"New files: {summary['new_found']}\n"
            f"Modified files: {summary['modified_found']}\n"
            f"Unchanged files: {summary['unchanged_found']}\n"
            f"Deleted files: {summary['deleted_found']}\n\n"
            f"Files imported: {summary['files_imported']}\n"
            f"Files removed: {summary['files_deleted']}\n"
            f"Files failed: {summary['files_failed']}\n\n"
            f"Previously failed/skipped: "
            f"{summary.get('previously_failed_found', 0)}\n"
            f"Resolved rows imported: "
            f"{summary['resolved_imported']}\n"
            f"Unresolved rows imported: "
            f"{summary['unresolved_imported']}\n"
            f"Invalid rows skipped: "
            f"{summary['invalid_skipped']}"
        )

        if summary["files_failed"] > 0:

            QMessageBox.warning(
                self,
                "Update Completed with Errors",
                message
            )

        else:

            QMessageBox.information(
                self,
                "Update Complete",
                message
            )

        self.update_progress_bar.setVisible(
            False
        )

        self.update_progress_label.setVisible(
            False
        )

    def database_update_failed(
        self,
        error_message
    ):
        """
        Handle an update failure.
        """

        self.update_button.setEnabled(
            True
        )

        self.change_folder_button.setEnabled(
            True
        )

        self.ignore_hidden_checkbox.setEnabled(
            True
        )

        self.update_button.setText(
            "Update Database"
        )

        self.status_label.setText(
            "Database update failed."
        )

        QMessageBox.critical(
            self,
            "Update Failed",
            (
                "The database could not be updated.\n\n"
                f"{error_message}\n\n"
                "Check the application log for more details."
            )
        )

        self.update_progress_bar.setVisible(
            False
        )

        self.update_progress_label.setVisible(
            False
        )

    def database_update_progress(
        self,
        current,
        total,
        message
    ):
        """
        Update the progress display while the
        database worker is running.
        """

        self.update_progress_label.setText(
            message
        )

        if total <= 0:
            return

        self.update_progress_bar.setRange(
            0,
            total
        )

        self.update_progress_bar.setValue(
            current
        )

    def open_unresolved_details(
        self,
        row,
        column
    ):
        """
        Open the detail window for an unresolved
        search result.
        """

        item = self.unresolved_table.item(
            row,
            0
        )

        if item is None:
            return

        unresolved_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        if unresolved_id is None:
            return

        self.unresolved_detail_window = (
            UnresolvedDetailWindow(
                unresolved_id
            )
        )

        self.unresolved_detail_window.show()

    def open_failed_files_window(self):
        """
        Open the window showing source files whose
        most recent import attempt failed.
        """

        if self.failed_files_window is None:

            self.failed_files_window = (
                FailedFilesWindow()
            )

        else:

            self.failed_files_window.refresh_failed_files()

        self.failed_files_window.show()

        self.failed_files_window.raise_()

        self.failed_files_window.activateWindow()

    def resize_unresolved_columns(self):

        available_width = (
            self.unresolved_table.viewport().width()
        )

        name_width = int(
            available_width * 0.25
        )

        description_width = int(
            available_width * 0.55
        )

        part_number_width = (
            available_width
            - name_width
            - description_width
            - 4
        )

        self.unresolved_table.setColumnWidth(
            0,
            name_width
        )

        self.unresolved_table.setColumnWidth(
            1,
            description_width
        )
 
        self.unresolved_table.setColumnWidth(
            2,
            part_number_width
        )

    def resizeEvent(self, event):

        super().resizeEvent(event)

        self.resize_unresolved_columns()