from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
)


class InfoContactsWindow(QDialog):
    """
    Window showing application, company,
    contact, and version information.
    """

    def __init__(
        self,
        parent=None,
    ):
        super().__init__(
            parent
        )

        self.setWindowTitle(
            "Info and Contacts"
        )

        self.resize(
            560,
            420
        )

        self.build_ui()

    def build_ui(self):

        layout = QVBoxLayout(
            self
        )

        layout.setContentsMargins(
            24,
            20,
            24,
            20,
        )

        layout.setSpacing(
            12
        )

        title_label = QLabel(
            "Info and Contacts"
        )

        title_label.setObjectName(
            "titleLabel"
        )

        layout.addWidget(
            title_label
        )

        self.info_browser = QTextBrowser()

        self.info_browser.setOpenExternalLinks(
            True
        )

        
        self.info_browser.setHtml(
            """
            <h2>Product Database Search Application</h2>

            <p>
                <b>Version:</b> 1.0.0 (Portfolio Edition)
            </p>

            <p>
                A Python desktop application for importing,
                standardizing, indexing, and searching product
                data from heterogeneous Excel workbooks.
            </p>

            <hr>

            <h3>Technologies</h3>

            <p>
                Python, PySide6, SQLite, pandas,
                openpyxl, and FTS5.
            </p>

            <h3>Project Information</h3>

            <p>
                This portfolio edition uses synthetic data
                and excludes company-specific information.
                Created and distributed by Chu Ba Anh. 
            </p>
            """
        )


        layout.addWidget(
            self.info_browser
        )

        button_layout = QHBoxLayout()

        button_layout.addStretch()

        close_button = QPushButton(
            "Close"
        )

        close_button.clicked.connect(
            self.close
        )

        button_layout.addWidget(
            close_button
        )

        layout.addLayout(
            button_layout
        )