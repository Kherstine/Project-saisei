"""
main.py - starts Saisei.

Run with:   python main.py
Needs:      pip install PyQt6
"""

import sys
import traceback

from PyQt6.QtWidgets import QApplication, QMessageBox

from auth_window import AuthWindow
from main_window import MainWindow
from storage import Storage
from styles import apply_theme


class SaiseiApp:
    """Owns the application and switches between the login and main windows."""

    def __init__(self):
        self.qt_app = QApplication(sys.argv)
        apply_theme(self.qt_app)
        sys.excepthook = self.handle_exception
        self.storage = Storage()
        self.auth_window = None
        self.main_window = None

    def run(self):
        if self.storage.load_warning:
            QMessageBox.warning(None, "Saisei", self.storage.load_warning)
        self.show_auth()
        return self.qt_app.exec()

    def show_auth(self):
        window = AuthWindow(self.storage)
        window.logged_in.connect(self.show_main)
        self.auth_window = window
        window.show()

    def show_main(self, user):
        old_auth = self.auth_window
        apply_theme(self.qt_app, user.profile.accent)     # the user's chosen accent color
        window = MainWindow(user)
        window.logged_out.connect(self.log_out)
        self.main_window = window
        window.show()
        if old_auth is not None:           # close the login window only after the new one is up
            old_auth.close()
        if user.skipped_records:
            QMessageBox.warning(
                window, "Saisei",
                f"{user.skipped_records} damaged record(s) in your save file were skipped.")

    def log_out(self):
        old_main = self.main_window
        apply_theme(self.qt_app)                           # back to the default accent
        self.show_auth()                   # show the login window first, then close the old one
        if old_main is not None:
            old_main.close()

    @staticmethod
    def handle_exception(exc_type, exc, tb):
        """Last safety net: show a message instead of crashing silently."""
        traceback.print_exception(exc_type, exc, tb)
        QMessageBox.critical(None, "Saisei", f"Something went wrong:\n{exc}")


def main():
    sys.exit(SaiseiApp().run())


if __name__ == "__main__":
    main()
