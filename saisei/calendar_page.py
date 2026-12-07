"""calendar_page.py - month calendar for 2026 with a day panel for events."""

import calendar
from datetime import date

from PyQt6.QtCore import QDate, Qt
from PyQt6.QtGui import QBrush, QColor, QTextCharFormat
from PyQt6.QtWidgets import (QCalendarWidget, QFrame, QHBoxLayout, QLabel, QListWidget,
                             QListWidgetItem, QMessageBox, QPushButton, QVBoxLayout, QWidget)

from dialogs import EventDialog
from models import YEAR
from qt_utils import to_pydate
from storage import StorageError


class CalendarPage(QWidget):
    def __init__(self, user):
        super().__init__()
        self._user = user

        title = QLabel(f"Calendar {YEAR}")
        title.setObjectName("title")
        subtitle = QLabel("Pick a day to see or add events")
        subtitle.setObjectName("muted")

        # The calendar widget itself is limited to 2026, so the user cannot
        # navigate to any other year.
        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(False)
        self.calendar.setVerticalHeaderFormat(
            QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        self.calendar.setFirstDayOfWeek(Qt.DayOfWeek.Sunday)
        self.calendar.setDateRange(QDate(YEAR, 1, 1), QDate(YEAR, 12, 31))
        today = date.today()
        start = today if today.year == YEAR else date(YEAR, 1, 1)
        self.calendar.setSelectedDate(QDate(start.year, start.month, start.day))

        legend = QLabel("Shaded days have an event or a task due. Today is underlined.")
        legend.setObjectName("muted")

        self.day_label = QLabel("")
        self.day_label.setObjectName("heading")
        self.day_label.setWordWrap(True)
        events_heading = QLabel("EVENTS")
        events_heading.setObjectName("heading")
        self.events_list = QListWidget()
        tasks_heading = QLabel("TASKS DUE")
        tasks_heading.setObjectName("heading")
        self.tasks_list = QListWidget()
        self.tasks_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)

        self.add_button = QPushButton("Add event")
        self.add_button.setObjectName("primary")
        self.delete_button = QPushButton("Delete event")
        self.delete_button.setObjectName("danger")
        buttons = QHBoxLayout()
        buttons.addWidget(self.add_button)
        buttons.addWidget(self.delete_button)

        self.status_label = QLabel("")
        self.status_label.setObjectName("muted")

        side = QVBoxLayout()
        side.setContentsMargins(16, 14, 16, 14)
        side.setSpacing(8)
        side.addWidget(self.day_label)
        side.addWidget(events_heading)
        side.addWidget(self.events_list, 3)
        side.addWidget(tasks_heading)
        side.addWidget(self.tasks_list, 2)
        side.addLayout(buttons)
        side.addWidget(self.status_label)

        calendar_card = QFrame()
        calendar_card.setObjectName("inner_card")
        calendar_layout = QVBoxLayout(calendar_card)
        calendar_layout.setContentsMargins(6, 6, 6, 6)
        calendar_layout.addWidget(self.calendar)
        side_card = QFrame()
        side_card.setObjectName("inner_card")
        side_card.setLayout(side)

        left = QVBoxLayout()
        left.addWidget(calendar_card, 1)
        left.addWidget(legend)

        body = QHBoxLayout()
        body.addLayout(left, 3)
        body.addWidget(side_card, 2)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 20, 26, 20)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addLayout(body, 1)

        self.calendar.selectionChanged.connect(self.show_day)
        self.calendar.currentPageChanged.connect(self.paint_month)
        self.events_list.itemSelectionChanged.connect(self.update_buttons)
        self.add_button.clicked.connect(self.on_add_event)
        self.delete_button.clicked.connect(self.on_delete_event)

        self.refresh()

    # --- showing data --------------------------------------------------
    def selected_day(self):
        return to_pydate(self.calendar.selectedDate())

    def refresh(self):
        self.paint_month(self.calendar.yearShown(), self.calendar.monthShown())
        self.show_day()

    def paint_month(self, year, month):
        """Shade the days of the visible month that contain something."""
        self.calendar.setDateTextFormat(QDate(), QTextCharFormat())   # clear old formats
        today = date.today()
        for number in range(1, calendar.monthrange(year, month)[1] + 1):
            day = date(year, month, number)
            has_items = self._user.has_items_on(day)
            if not has_items and day != today:
                continue
            text_format = QTextCharFormat()
            if has_items:
                text_format.setFontWeight(700)
                text_format.setBackground(QBrush(QColor("#fde8ee")))
                text_format.setForeground(QBrush(QColor("#6e3b4a")))
            if day == today:
                text_format.setFontUnderline(True)
            self.calendar.setDateTextFormat(QDate(year, month, number), text_format)

    def show_day(self):
        day = self.selected_day()
        self.day_label.setText(f"{day:%A, %B} {day.day}, {day.year}")

        self.events_list.clear()
        events = self._user.events_on(day)
        for event in events:
            item = QListWidgetItem(event.describe(day))
            item.setData(Qt.ItemDataRole.UserRole, event.item_id)
            self.events_list.addItem(item)
        if not events:
            placeholder = QListWidgetItem("No events.")
            placeholder.setFlags(Qt.ItemFlag.NoItemFlags)
            self.events_list.addItem(placeholder)

        self.tasks_list.clear()
        tasks = self._user.tasks_due_on(day)
        for task in tasks:
            self.tasks_list.addItem(task.describe(day))
        if not tasks:
            self.tasks_list.addItem("No tasks due.")
        self.update_buttons()

    def selected_event_id(self):
        item = self.events_list.currentItem()
        if item is None or not self.events_list.selectedItems():
            return None
        return item.data(Qt.ItemDataRole.UserRole)

    def update_buttons(self):
        self.delete_button.setEnabled(self.selected_event_id() is not None)

    # --- user actions ----------------------------------------------------
    def on_add_event(self):
        dialog = EventDialog(self, self.selected_day())
        if not dialog.exec() or dialog.event is None:
            return
        try:
            self._user.add_event(dialog.event)
        except StorageError as exc:
            QMessageBox.critical(self, "Could not save", str(exc))
            return
        self.status_label.setText(f'Event "{dialog.event.title}" created.')
        self.refresh()

    def on_delete_event(self):
        event_id = self.selected_event_id()
        if event_id is None:
            QMessageBox.information(self, "Select an event", "Please select an event first.")
            return
        answer = QMessageBox.question(
            self, "Delete event",
            "Delete the selected event? If it repeats, every repeat is removed too.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self._user.delete_event(event_id)
        except StorageError as exc:
            QMessageBox.critical(self, "Could not save", str(exc))
            return
        self.status_label.setText("Event deleted.")
        self.refresh()
