import sys

from PySide6.QtWidgets import QApplication

from app.ui.main_window import MainWindow


from app.ui.styles import APP_STYLESHEET

from app.database.db import initialize_database

def main():

    initialize_database()

    app = QApplication(
        sys.argv
    )

    app.setStyleSheet(
        APP_STYLESHEET
    )

    window = MainWindow()

    window.show()

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()
