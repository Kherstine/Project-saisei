"""auth_window.py - log in / sign up screen (a small retro window)."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QLabel, QLineEdit, QPushButton, QVBoxLayout

from retro_window import RetroWindow
from storage import StorageError


class AuthWindow(RetroWindow):
    logged_in = pyqtSignal(object)           # emits the UserData of the user

    def __init__(self, storage):
        super().__init__("Saisei.exe", resizable=False)
        self._storage = storage
        self._signup_mode = False
        self.setFixedSize(460, 620)

        logo = QLabel("S")
        logo.setObjectName("logo")
        logo.setFixedSize(76, 76)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title = QLabel("Saisei")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.subtitle = QLabel("Log in to continue")
        self.subtitle.setObjectName("muted")
        self.subtitle.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_input = QLineEdit()
        self.confirm_input.setPlaceholderText("Confirm password")
        self.confirm_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_input.hide()

        self.error_label = QLabel("")
        self.error_label.setObjectName("error")
        self.error_label.setWordWrap(True)

        self.submit_button = QPushButton("Log in")
        self.submit_button.setObjectName("primary")
        self.switch_button = QPushButton("No account yet? Sign up")
        self.switch_button.setObjectName("link")

        layout = QVBoxLayout(self.body)
        layout.setContentsMargins(48, 28, 48, 32)
        layout.setSpacing(12)
        layout.addWidget(logo, 0, Qt.AlignmentFlag.AlignHCenter)
        for widget in (title, self.subtitle, self.username_input, self.password_input,
                       self.confirm_input, self.error_label, self.submit_button,
                       self.switch_button):
            layout.addWidget(widget)
        layout.addStretch()

        self.submit_button.clicked.connect(self.on_submit)
        self.switch_button.clicked.connect(self.toggle_mode)
        self.username_input.returnPressed.connect(self.on_submit)
        self.password_input.returnPressed.connect(self.on_submit)
        self.confirm_input.returnPressed.connect(self.on_submit)

    def toggle_mode(self):
        self._signup_mode = not self._signup_mode
        self.confirm_input.setVisible(self._signup_mode)
        self.confirm_input.clear()
        self.error_label.clear()
        if self._signup_mode:
            self.subtitle.setText("Create your account")
            self.submit_button.setText("Create account")
            self.switch_button.setText("Already have an account? Log in")
        else:
            self.subtitle.setText("Log in to continue")
            self.submit_button.setText("Log in")
            self.switch_button.setText("No account yet? Sign up")

    def on_submit(self):
        username = self.username_input.text()
        password = self.password_input.text()
        if not username.strip() or not password:
            self.error_label.setText("Please enter your username and password.")
            return
        try:
            if self._signup_mode:
                if password != self.confirm_input.text():
                    raise StorageError("Passwords do not match.")
                self._storage.register(username, password)
            user = self._storage.authenticate(username, password)
        except StorageError as exc:
            self.error_label.setText(str(exc))
            return
        self.password_input.clear()
        self.confirm_input.clear()
        self.error_label.clear()
        self.logged_in.emit(user)
