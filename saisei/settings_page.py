"""settings_page.py - account, accent color, and log out."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout, QLabel,
                             QMessageBox, QPushButton, QVBoxLayout, QWidget)

from colors import ACCENT_CATEGORIES, category_of
from storage import StorageError
from styles import apply_theme
from tasks_page import clear_layout


class SettingsPage(QWidget):
    logout_requested = pyqtSignal()

    def __init__(self, user):
        super().__init__()
        self._user = user
        self._category = category_of(user.profile.accent) or "Pastel"

        title = QLabel("Settings")
        title.setObjectName("title")

        # --- account card
        account_heading = QLabel("ACCOUNT")
        account_heading.setObjectName("heading")
        account = QLabel(f"Logged in as {user.username}")
        location = QLabel(f"Your data is saved in:\n{user.storage_path}")
        location.setObjectName("muted")
        location.setWordWrap(True)
        self.logout_button = QPushButton("Log out")
        self.logout_button.setObjectName("danger")
        account_card = QFrame()
        account_card.setObjectName("inner_card")
        account_layout = QVBoxLayout(account_card)
        account_layout.setContentsMargins(18, 14, 18, 16)
        account_layout.setSpacing(8)
        account_layout.addWidget(account_heading)
        account_layout.addWidget(account)
        account_layout.addWidget(location)
        row = QHBoxLayout()
        row.addWidget(self.logout_button)
        row.addStretch()
        account_layout.addLayout(row)

        # --- accent color card
        accent_heading = QLabel("ACCENT COLOR")
        accent_heading.setObjectName("heading")
        self.category_group = QButtonGroup(self)
        self.category_group.setExclusive(True)
        categories = QHBoxLayout()
        for name in ACCENT_CATEGORIES:
            button = QPushButton(name)
            button.setObjectName("pill")
            button.setCheckable(True)
            button.setChecked(name == self._category)
            button.clicked.connect(lambda _checked=False, n=name: self.set_category(n))
            self.category_group.addButton(button)
            categories.addWidget(button)
        categories.addStretch()
        self.swatch_row = QHBoxLayout()
        self.swatch_row.setSpacing(10)
        self.caption = QLabel("")
        self.caption.setObjectName("muted")
        accent_card = QFrame()
        accent_card.setObjectName("inner_card")
        accent_layout = QVBoxLayout(accent_card)
        accent_layout.setContentsMargins(18, 14, 18, 16)
        accent_layout.setSpacing(10)
        accent_layout.addWidget(accent_heading)
        accent_layout.addLayout(categories)
        accent_layout.addLayout(self.swatch_row)
        accent_layout.addWidget(self.caption)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 20, 26, 20)
        layout.setSpacing(14)
        layout.addWidget(title)
        layout.addWidget(account_card)
        layout.addWidget(accent_card)
        layout.addStretch()

        self.logout_button.clicked.connect(self.on_logout_clicked)
        self.render_swatches()

    # --- accent color --------------------------------------------------
    def set_category(self, name):
        self._category = name
        self.render_swatches()

    def render_swatches(self):
        clear_layout(self.swatch_row)
        current = self._user.profile.accent.lower()
        current_name = None
        for name, color in ACCENT_CATEGORIES[self._category]:
            selected = color.lower() == current
            if selected:
                current_name = name
            border = "3px solid #3a3434" if selected else "1px solid rgba(0, 0, 0, 0.25)"
            button = QPushButton()
            button.setFixedSize(42, 42)
            button.setToolTip(name)
            button.setStyleSheet(
                f"QPushButton {{ background: {color}; border: {border}; border-radius: 21px; "
                f"padding: 0; }}")
            button.clicked.connect(lambda _checked=False, c=color, n=name: self.choose(c, n))
            self.swatch_row.addWidget(button)
        self.swatch_row.addStretch()
        if current_name:
            self.caption.setText(f"Current accent: {current_name}")
        else:
            self.caption.setText("Pick a color to change the look of Saisei.")

    def choose(self, color, name):
        try:
            self._user.set_accent(color)
        except StorageError as exc:
            QMessageBox.critical(self, "Could not save", str(exc))
            return
        apply_theme(QApplication.instance(), color)        # restyle the whole app now
        self.render_swatches()
        self.caption.setText(f"Accent changed to {name}.")

    # --- log out -------------------------------------------------------
    def on_logout_clicked(self):
        answer = QMessageBox.question(
            self, "Log out", "Are you sure you want to log out?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes:
            self.logout_requested.emit()
