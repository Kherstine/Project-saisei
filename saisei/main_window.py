"""main_window.py - landscape layout: profile card on the left, tabbed card on the right."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (QButtonGroup, QFrame, QHBoxLayout, QPushButton, QStackedWidget,
                             QVBoxLayout)

from archive_page import ArchivePage
from calendar_page import CalendarPage
from profile_card import ProfileCard
from retro_window import RetroWindow
from settings_page import SettingsPage
from tasks_page import TasksPage


class MainWindow(RetroWindow):
    logged_out = pyqtSignal()

    def __init__(self, user):
        super().__init__(f"{user.profile.display_name}.exe")
        self._user = user
        self.resize(1200, 760)
        self.setMinimumSize(1040, 680)

        self.profile_card = ProfileCard(user)
        self.profile_card.setFixedWidth(320)

        self.pages = QStackedWidget()
        self.tasks_page = TasksPage(user)
        self.calendar_page = CalendarPage(user)
        self.archive_page = ArchivePage(user)
        self.settings_page = SettingsPage(user)
        for page in (self.tasks_page, self.calendar_page, self.archive_page, self.settings_page):
            self.pages.addWidget(page)

        # tab strip (Tasks / Calendar / Archive / Settings) + zoom button
        tab_bar = QFrame()
        tab_bar.setObjectName("tabbar")
        tab_layout = QHBoxLayout(tab_bar)
        tab_layout.setContentsMargins(14, 8, 14, 8)
        tab_layout.setSpacing(6)
        self.tab_group = QButtonGroup(self)
        self.tab_group.setExclusive(True)
        for index, label in enumerate(("Tasks", "Calendar", "Archive", "Settings")):
            button = QPushButton(label)
            button.setObjectName("tab")
            button.setCheckable(True)
            self.tab_group.addButton(button, index)
            tab_layout.addWidget(button)
            if index == 0:
                button.setChecked(True)
        tab_layout.addStretch()
        zoom_button = QPushButton("\u2922")
        zoom_button.setObjectName("icon")
        zoom_button.setToolTip("Make the window bigger or smaller")
        zoom_button.clicked.connect(self.toggle_maximized)
        tab_layout.addWidget(zoom_button)

        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)
        card_layout.addWidget(tab_bar)
        card_layout.addWidget(self.pages, 1)

        body_layout = QHBoxLayout(self.body)
        body_layout.setContentsMargins(20, 16, 20, 20)
        body_layout.setSpacing(18)
        body_layout.addWidget(self.profile_card)
        body_layout.addWidget(card, 1)

        self.tab_group.idClicked.connect(self.go_to)
        self.profile_card.profile_changed.connect(self.on_profile_changed)
        self.settings_page.logout_requested.connect(self.logged_out)

    def go_to(self, index):
        self.pages.setCurrentIndex(index)
        page = self.pages.widget(index)
        if hasattr(page, "refresh"):
            page.refresh()                 # always show up-to-date data

    def on_profile_changed(self):
        self.set_title(f"{self._user.profile.display_name}.exe")
