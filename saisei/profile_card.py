"""profile_card.py - the profile panel: photo, name, year level and birthday (editable)."""

from PyQt6.QtCore import QDate, Qt, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDateEdit, QFileDialog, QFrame, QHBoxLayout,
                             QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout)

from models import GRADE_LEVELS, MAX_NAME
from qt_utils import rounded_pixmap, to_pydate
from storage import StorageError

AVATAR_WIDTH = 190
AVATAR_HEIGHT = 210


class ProfileCard(QFrame):
    profile_changed = pyqtSignal()

    def __init__(self, user):
        super().__init__()
        self.setObjectName("card")
        self._user = user

        self.avatar_label = QLabel()
        self.avatar_label.setObjectName("avatar")
        self.avatar_label.setFixedSize(AVATAR_WIDTH, AVATAR_HEIGHT)
        self.avatar_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.photo_button = QPushButton("Change photo")

        self.name_input = QLineEdit()
        self.name_input.setMaxLength(MAX_NAME)
        self.grade_input = QComboBox()
        self.grade_input.addItems(GRADE_LEVELS)

        self.birthday_check = QCheckBox("Set birthday")
        self.birthday_input = QDateEdit()
        self.birthday_input.setCalendarPopup(True)
        self.birthday_input.setDisplayFormat("MMMM d, yyyy")
        self.birthday_input.setDateRange(QDate(1900, 1, 1), QDate.currentDate())
        self.birthday_check.toggled.connect(self.birthday_input.setEnabled)

        self.save_button = QPushButton("Save changes")
        self.save_button.setObjectName("primary")
        self.error_label = QLabel("")
        self.error_label.setObjectName("error")
        self.error_label.setWordWrap(True)
        self.status_label = QLabel("")
        self.status_label.setObjectName("muted")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 18)
        layout.setSpacing(6)
        layout.addWidget(self.avatar_label, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.photo_button)
        layout.addSpacing(6)
        layout.addWidget(self._label("Full name"))
        layout.addWidget(self.name_input)
        layout.addWidget(self._label("Grade / year"))
        layout.addWidget(self.grade_input)
        layout.addWidget(self._label("Birthday"))
        row = QHBoxLayout()
        row.addWidget(self.birthday_check)
        layout.addLayout(row)
        layout.addWidget(self.birthday_input)
        layout.addSpacing(4)
        layout.addWidget(self.save_button)
        layout.addWidget(self.error_label)
        layout.addWidget(self.status_label)
        layout.addStretch()

        self.photo_button.clicked.connect(self.on_change_photo)
        self.save_button.clicked.connect(self.on_save)
        self.load()

    @staticmethod
    def _label(text):
        label = QLabel(text)
        label.setObjectName("field_label")
        return label

    def load(self):
        """Fill the form from the saved profile."""
        profile = self._user.profile
        self.name_input.setText(profile.display_name)
        self.grade_input.setCurrentText(profile.grade)
        if profile.birthday:
            self.birthday_check.setChecked(True)
            self.birthday_input.setDate(QDate(profile.birthday.year, profile.birthday.month,
                                              profile.birthday.day))
        else:
            self.birthday_check.setChecked(False)
            self.birthday_input.setDate(QDate.currentDate().addYears(-18))
        self.birthday_input.setEnabled(self.birthday_check.isChecked())
        self.show_avatar()

    def show_avatar(self):
        path = self._user.avatar_path
        pixmap = rounded_pixmap(path, AVATAR_WIDTH, AVATAR_HEIGHT, 18) if path else None
        if pixmap is not None:
            self.avatar_label.setText("")
            self.avatar_label.setPixmap(pixmap)
        else:
            self.avatar_label.setPixmap(QPixmap())
            self.avatar_label.setText(self._user.profile.display_name[:1].upper())

    def on_change_photo(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose a profile picture", "",
            "Images (*.png *.jpg *.jpeg *.gif *.bmp *.webp)")
        if not path:
            return
        if QPixmap(path).isNull():
            self.error_label.setText("That file could not be opened as an image.")
            return
        try:
            self._user.set_avatar(path)
        except StorageError as exc:
            self.error_label.setText(str(exc))
            return
        self.error_label.clear()
        self.status_label.setText("Photo updated.")
        self.show_avatar()
        self.profile_changed.emit()

    def on_save(self):
        birthday = None
        if self.birthday_check.isChecked():
            birthday = to_pydate(self.birthday_input.date())
        try:
            self._user.update_profile(self.name_input.text(), self.grade_input.currentText(),
                                      birthday)
        except ValueError as exc:                       # invalid input
            self.error_label.setText(str(exc))
            self.status_label.clear()
            return
        except StorageError as exc:                     # could not save
            QMessageBox.critical(self, "Could not save", str(exc))
            return
        self.error_label.clear()
        self.status_label.setText("Saved.")
        self.name_input.setText(self._user.profile.display_name)
        self.show_avatar()
        self.profile_changed.emit()
