"""
retro_window.py - the frameless, rounded "retro window" shell used by every window.

It draws its own title bar with three dots (close, minimize, zoom), can be dragged
by that bar, and can be resized from the bottom-right corner.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QPushButton, QSizeGrip,
                             QVBoxLayout, QWidget)


class TitleBar(QFrame):
    def __init__(self, window, title):
        super().__init__()
        self._window = window
        self.setObjectName("title_bar")
        self.setFixedHeight(46)

        close_button = QPushButton()
        close_button.setObjectName("dot_close")
        close_button.setToolTip("Close")
        minimize_button = QPushButton()
        minimize_button.setObjectName("dot_min")
        minimize_button.setToolTip("Minimize")
        zoom_button = QPushButton()
        zoom_button.setObjectName("dot_zoom")
        zoom_button.setToolTip("Zoom")
        for button in (close_button, minimize_button, zoom_button):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        close_button.clicked.connect(window.close)
        minimize_button.clicked.connect(window.showMinimized)
        zoom_button.clicked.connect(window.toggle_maximized)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("window_title")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 0, 18, 0)
        layout.setSpacing(8)
        layout.addWidget(close_button)
        layout.addWidget(minimize_button)
        layout.addWidget(zoom_button)
        layout.addWidget(self.title_label, 1)
        layout.addSpacing(64)                 # balances the three dots so the title stays centered

    def set_title(self, text):
        self.title_label.setText(text)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self._window.windowHandle()
            if handle is not None:
                handle.startSystemMove()      # drag the window by its title bar
        event.accept()

    def mouseDoubleClickEvent(self, event):
        self._window.toggle_maximized()
        event.accept()


class RetroWindow(QWidget):
    """Base class: put your content in self.body (a plain QWidget)."""

    def __init__(self, title, resizable=True):
        super().__init__()
        self.setWindowTitle(title)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        frame = QFrame()
        frame.setObjectName("window_frame")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(frame)

        self.title_bar = TitleBar(self, title)
        self.body = QWidget()
        frame_layout = QVBoxLayout(frame)
        frame_layout.setContentsMargins(0, 0, 0, 0)
        frame_layout.setSpacing(0)
        frame_layout.addWidget(self.title_bar)
        frame_layout.addWidget(self.body, 1)

        self._grip = None
        if resizable:
            self._grip = QSizeGrip(self)
            self._grip.setFixedSize(18, 18)

    def set_title(self, text):
        self.setWindowTitle(text)
        self.title_bar.set_title(text)

    def toggle_maximized(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._grip is not None:
            self._grip.move(self.width() - self._grip.width() - 8,
                            self.height() - self._grip.height() - 8)
            self._grip.raise_()
