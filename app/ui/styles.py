APP_STYLESHEET = """
QMainWindow {
    background-color: #f5f6f8;
}

QWidget {
    font-size: 13px;
}

QLabel#titleLabel {
    font-size: 24px;
    font-weight: 600;
}

QLabel#sectionLabel {
    font-size: 14px;
    font-weight: 600;
}

QLineEdit {
    padding: 7px;
    border: 1px solid #c5c9d0;
    border-radius: 5px;
    background-color: white;
}

QLineEdit:focus {
    border: 1px solid #4f7cff;
}

QPushButton {
    padding: 7px 14px;
    border: 1px solid #bfc4cc;
    border-radius: 5px;
    background-color: white;
}

QPushButton:hover {
    background-color: #eef1f5;
}

QPushButton:pressed {
    background-color: #e2e6ec;
}

QPushButton:disabled {
    color: #999999;
    background-color: #eeeeee;
}

QPushButton#primaryButton {
    background-color: #356ae6;
    color: white;
    border: none;
}

QPushButton#primaryButton:hover {
    background-color: #2d5fcf;
}

QTableWidget {
    background-color: white;
    border: 1px solid #d5d8de;
    gridline-color: #e5e7eb;
    selection-background-color: #dce7ff;
    selection-color: black;
}

QHeaderView::section {
    background-color: #eceff3;
    padding: 7px;
    border: none;
    border-right: 1px solid #d5d8de;
    font-weight: 600;
}

QProgressBar {
    border: 1px solid #c5c9d0;
    border-radius: 4px;
    text-align: center;
    background-color: white;
}

QProgressBar::chunk {
    background-color: #356ae6;
    border-radius: 3px;
}

QPushButton#headerButton {
    padding: 5px 10px;
}
"""