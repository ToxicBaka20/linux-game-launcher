"""Dark theme stylesheet for the Linux Game Launcher."""

DARK_THEME_QSS = """
QMainWindow, QDialog {
    background-color: #0f1117;
    color: #e6edf3;
    font-family: "Inter", "Segoe UI", "Noto Sans", sans-serif;
    font-size: 13px;
}

QWidget#Sidebar {
    background-color: #161b22;
    border-right: 1px solid #262c36;
}

QLabel#AppTitle {
    font-size: 17px;
    font-weight: 700;
    color: #f0f6fc;
    padding: 4px 0;
}

QLabel#MutedLabel {
    color: #8b949e;
    font-size: 12px;
}

QPushButton {
    background-color: #21262d;
    color: #e6edf3;
    border: 1px solid #30363d;
    border-radius: 6px;
    padding: 6px 12px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #2d333b;
    border-color: #484f58;
}

QPushButton:pressed {
    background-color: #1b1f24;
}

QPushButton#PrimaryButton {
    background-color: #2f81f7;
    color: #ffffff;
    border: 1px solid #388bfd;
    font-weight: 600;
}

QPushButton#PrimaryButton:hover {
    background-color: #388bfd;
}

QPushButton#PlayButton {
    background-color: #238636;
    color: #ffffff;
    border: 1px solid #2ea043;
    font-weight: 600;
    padding: 6px 14px;
}

QPushButton#PlayButton:hover {
    background-color: #2ea043;
}

QPushButton#StopButton {
    background-color: #da3633;
    color: #ffffff;
    border: 1px solid #f85149;
    font-weight: 600;
    padding: 6px 14px;
}

QPushButton#SidebarNav {
    background-color: transparent;
    border: none;
    border-radius: 6px;
    text-align: left;
    padding: 8px 12px;
    color: #b1bac4;
    font-weight: 500;
}

QPushButton#SidebarNav:hover {
    background-color: #21262d;
    color: #f0f6fc;
}

QPushButton#SidebarNav[active="true"] {
    background-color: #1f6feb33;
    color: #58a6ff;
    font-weight: 600;
}

QFrame#GameCard {
    background-color: #161b22;
    border: 1px solid #262c36;
    border-radius: 10px;
}

QFrame#GameCard:hover {
    border-color: #388bfd;
}

QLabel#CardTitle {
    font-size: 14px;
    font-weight: 600;
    color: #f0f6fc;
}

QLabel#RunnerBadge {
    background-color: #21262d;
    color: #79c0ff;
    border: 1px solid #30363d;
    border-radius: 4px;
    padding: 2px 6px;
    font-size: 11px;
    font-weight: 600;
}

QLineEdit, QPlainTextEdit, QComboBox, QListWidget {
    background-color: #0d1117;
    color: #e6edf3;
    border: 1px solid #30363d;
    border-radius: 6px;
    padding: 6px 8px;
}

QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus {
    border-color: #388bfd;
}

QTabWidget::pane {
    border: 1px solid #262c36;
    border-radius: 6px;
    background-color: #161b22;
    padding: 8px;
}

QTabBar::tab {
    background-color: #0d1117;
    color: #8b949e;
    border: 1px solid #262c36;
    padding: 6px 14px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 2px;
}

QTabBar::tab:selected {
    background-color: #161b22;
    color: #f0f6fc;
    border-bottom-color: #161b22;
}

QScrollArea {
    border: none;
    background-color: transparent;
}

QStatusBar {
    background-color: #161b22;
    color: #8b949e;
    border-top: 1px solid #262c36;
}
"""
