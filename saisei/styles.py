"""
styles.py - the pastel "retro window" theme.

Every color comes from one accent color (see colors.py), so changing the accent
in Settings restyles the whole application.
"""

import sys
from string import Template

from PyQt6.QtGui import QColor, QFontDatabase, QPalette

from colors import DEFAULT_ACCENT, is_valid_hex, make_theme

QSS = Template("""
/* ---------- window chrome ---------- */
QFrame#window_frame { background: $bg; border: 1px solid $line; border-radius: 22px; }
QFrame#title_bar { background: $bar; border: none; border-bottom: 1px solid $line; border-top-left-radius: 21px; border-top-right-radius: 21px; }
QLabel#window_title { color: $muted; font-size: 15px; }
QPushButton#dot_close, QPushButton#dot_min, QPushButton#dot_zoom { padding: 0; min-width: 16px; max-width: 16px; min-height: 16px; max-height: 16px; border: 1px solid $line; border-radius: 8px; }
QPushButton#dot_close { background: $line; }
QPushButton#dot_min { background: #ffffff; }
QPushButton#dot_zoom { background: $pill; }
QPushButton#dot_close:hover { background: $text; }
QPushButton#dot_min:hover { background: $soft; }
QPushButton#dot_zoom:hover { background: $accent; }
QDialog { background: $bg; }

/* ---------- cards and tabs ---------- */
QFrame#card { background: #ffffff; border: 1px solid $line; border-radius: 22px; }
QFrame#inner_card { background: #ffffff; border: 1px solid $line; border-radius: 16px; }
QFrame#tabbar { background: $bar; border: none; border-bottom: 1px solid $line; border-top-left-radius: 21px; border-top-right-radius: 21px; }
QPushButton#tab { background: transparent; border: 1px solid transparent; border-radius: 14px; padding: 9px 22px; font-size: 17px; }
QPushButton#tab:hover { background: $soft; }
QPushButton#tab:checked { background: #ffffff; border: 1px solid $line; }

/* ---------- buttons ---------- */
QPushButton { padding: 8px 18px; border: 1px solid $line; border-radius: 14px; background: $soft; color: $text; }
QPushButton:hover { background: $pill; }
QPushButton:pressed { background: $accent; }
QPushButton:disabled { color: $muted; background: #f4f4f4; border: 1px solid #d8d8d8; }
QPushButton#primary { background: $accent; color: $on_accent; }
QPushButton#primary:hover { background: $pill; color: $text; }
QPushButton#danger { color: #b3261e; background: #fdeceb; border: 1px solid #b3261e; }
QPushButton#danger:hover { background: #f9d3d0; }
QPushButton#danger:disabled { color: $muted; background: #f4f4f4; border: 1px solid #d8d8d8; }
QPushButton#link { background: transparent; border: none; color: $text; padding: 4px; }
QPushButton#icon { background: transparent; border: none; font-size: 22px; padding: 4px 10px; color: $muted; }
QPushButton#icon:hover { background: $soft; color: $text; }
QPushButton#fab { font-size: 28px; padding: 0 0 3px 0; min-width: 54px; max-width: 54px; min-height: 54px; max-height: 54px; border-radius: 18px; background: $soft; }
QPushButton#check { background: #ffffff; border: 1px solid $line; border-radius: 12px; min-width: 40px; max-width: 40px; min-height: 40px; max-height: 40px; padding: 0; font-size: 20px; color: rgba(0, 0, 0, 0); }
QPushButton#check:hover { background: $soft; color: $line; }
QPushButton#check:pressed { background: $accent; color: $line; }
QPushButton#pill { border-radius: 16px; padding: 6px 16px; background: $pill; }
QPushButton#pill:checked { background: $accent; color: $on_accent; }

/* ---------- labels ---------- */
QLabel#title { font-size: 30px; color: $text; }
QLabel#heading { font-size: 12px; color: $muted; }
QLabel#field_label { font-size: 14px; color: $muted; }
QLabel#muted { color: $muted; }
QLabel#error { color: #b3261e; }
QLabel#alert { background: $soft; border: 1px solid $line; border-radius: 14px; padding: 8px 14px; color: $text; }
QLabel#pill_label { background: $pill; border: 1px solid $line; border-radius: 16px; padding: 6px 18px; color: $text; }
QLabel#star { background: $soft; border: 1px solid $line; border-radius: 14px; font-size: 24px; }
QLabel#avatar { background: $soft; border: 1px solid $line; border-radius: 18px; font-size: 72px; color: $line; }
QLabel#logo { background: $accent; color: $on_accent; border: 1px solid $line; border-radius: 20px; font-size: 36px; }
QLabel#task_title { font-size: 19px; color: $text; }
QLabel#task_sub { font-size: 16px; color: $muted; }
QLabel#task_meta { font-size: 14px; color: $muted; }
QFrame#task_card { background: #ffffff; border: 1px solid $line; border-radius: 20px; }

/* ---------- inputs ---------- */
QLineEdit, QPlainTextEdit { background: $soft; border: 1px solid $line; border-radius: 12px; padding: 8px 12px; color: $text; selection-background-color: $accent; selection-color: $on_accent; }
QLineEdit:focus, QPlainTextEdit:focus { border: 1px solid $text; }

/* ---------- lists, scrolling ---------- */
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QListWidget { background: transparent; border: none; outline: 0; }
QListWidget::item { padding: 8px 10px; border-radius: 10px; }
QListWidget::item:selected { background: $soft; color: $text; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: $pill; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }

/* ---------- calendar ---------- */
QCalendarWidget QWidget#qt_calendar_navigationbar { background: $soft; border-bottom: 1px solid $line; }
QCalendarWidget QToolButton { background: transparent; color: $text; font-size: 15px; padding: 6px 10px; border: none; border-radius: 10px; }
QCalendarWidget QToolButton:hover { background: $pill; }
QCalendarWidget QSpinBox { background: transparent; border: none; font-size: 15px; }
QCalendarWidget QAbstractItemView:enabled { font-size: 14px; color: $text; background: #ffffff; selection-background-color: $accent; selection-color: $on_accent; outline: 0; }
QCalendarWidget QAbstractItemView:disabled { color: #c9c4c4; }
""")


def apply_theme(app, accent=DEFAULT_ACCENT):
    """(Re)style the whole application from one accent color."""
    if not is_valid_hex(accent):
        accent = DEFAULT_ACCENT
    theme = make_theme(accent)

    font = QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont)
    font.setPointSize(13 if sys.platform == "darwin" else 10)
    app.setFont(font)
    app.setStyle("Fusion")

    palette = QPalette()
    roles = {
        QPalette.ColorRole.Window: theme["bg"],
        QPalette.ColorRole.WindowText: theme["text"],
        QPalette.ColorRole.Base: theme["soft"],
        QPalette.ColorRole.AlternateBase: theme["bg"],
        QPalette.ColorRole.Text: theme["text"],
        QPalette.ColorRole.Button: theme["soft"],
        QPalette.ColorRole.ButtonText: theme["text"],
        QPalette.ColorRole.Highlight: theme["accent"],
        QPalette.ColorRole.HighlightedText: theme["on_accent"],
        QPalette.ColorRole.ToolTipBase: "#ffffff",
        QPalette.ColorRole.ToolTipText: theme["text"],
        QPalette.ColorRole.PlaceholderText: theme["muted"],
    }
    for role, color in roles.items():
        palette.setColor(role, QColor(color))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText,
                 QPalette.ColorRole.WindowText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(theme["muted"]))
    app.setPalette(palette)
    app.setStyleSheet(QSS.safe_substitute(theme))
