"""dialogs.py - the "Add task" and "Add event" forms (each with Create / Cancel)."""

from datetime import date, datetime

from PyQt6.QtCore import QDate, QDateTime, QTime
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDateTimeEdit, QDialog, QFormLayout,
                             QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
                             QPushButton, QVBoxLayout)

from models import (MAX_DESCRIPTION, MAX_TITLE, PRIORITIES, REPEATS, YEAR, Event, Task)
from qt_utils import to_qdatetime, to_pydatetime

DATE_TIME_FORMAT = "MM/dd/yyyy hh:mm AP"
DATE_FORMAT = "MM/dd/yyyy"


def year_range():
    """The only dates the prototype accepts: all of 2026."""
    return (QDateTime(QDate(YEAR, 1, 1), QTime(0, 0)),
            QDateTime(QDate(YEAR, 12, 31), QTime(23, 59)))


def make_date_time_edit(value):
    edit = QDateTimeEdit()
    edit.setCalendarPopup(True)
    edit.setDisplayFormat(DATE_TIME_FORMAT)
    low, high = year_range()
    edit.setDateTimeRange(low, high)
    edit.setDateTime(to_qdatetime(value))
    return edit


def build_buttons(dialog, create_slot):
    create_button = QPushButton("Create")
    create_button.setObjectName("primary")
    create_button.setDefault(True)
    cancel_button = QPushButton("Cancel")
    create_button.clicked.connect(create_slot)
    cancel_button.clicked.connect(dialog.reject)
    row = QHBoxLayout()
    row.addStretch()
    row.addWidget(cancel_button)
    row.addWidget(create_button)
    return row


# ----------------------------------------------------------------------
class TaskDialog(QDialog):
    """Collects a task. After exec() succeeds, the new Task is in `self.task`."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.task = None
        self.setWindowTitle("Add task")
        self.setModal(True)
        self.setMinimumWidth(440)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("What do you need to do?")
        self.name_input.setMaxLength(MAX_TITLE)
        self.description_input = QPlainTextEdit()
        self.description_input.setPlaceholderText("Description (optional)")
        self.description_input.setFixedHeight(72)
        self.priority_input = QComboBox()
        self.priority_input.addItems(PRIORITIES)
        self.priority_input.setCurrentText("None")

        now = datetime.now()
        start_day = now.date() if now.year == YEAR else date(YEAR, 1, 1)
        default_deadline = datetime(start_day.year, start_day.month, start_day.day, 23, 59)
        self.deadline_check = QCheckBox("Add a deadline")
        self.deadline_input = make_date_time_edit(default_deadline)
        self.deadline_input.setEnabled(False)
        self.deadline_check.toggled.connect(self.deadline_input.setEnabled)

        self.error_label = QLabel("")
        self.error_label.setObjectName("error")
        self.error_label.setWordWrap(True)

        form = QFormLayout()
        form.addRow("Task", self.name_input)
        form.addRow("Description", self.description_input)
        form.addRow("Priority", self.priority_input)
        form.addRow("", self.deadline_check)
        form.addRow("Deadline", self.deadline_input)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.error_label)
        layout.addLayout(build_buttons(self, self.on_create))

    def on_create(self):
        deadline = None
        if self.deadline_check.isChecked():
            deadline = to_pydatetime(self.deadline_input.dateTime())
            if deadline < datetime.now():
                answer = QMessageBox.question(
                    self, "Deadline already passed",
                    "That deadline has already passed. Keep it anyway?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No)
                if answer != QMessageBox.StandardButton.Yes:
                    return
        description = self.description_input.toPlainText()
        if len(description.strip()) > MAX_DESCRIPTION:
            self.error_label.setText(
                f"The description must be {MAX_DESCRIPTION} characters or fewer.")
            return
        try:
            self.task = Task(
                name=self.name_input.text(),
                description=description,
                priority=self.priority_input.currentText(),
                deadline=deadline,
            )
        except ValueError as exc:
            self.error_label.setText(str(exc))
            return
        self.accept()


# ----------------------------------------------------------------------
class EventDialog(QDialog):
    """Collects an event for a chosen day. After exec() succeeds, see `self.event`."""

    def __init__(self, parent, day):
        super().__init__(parent)
        self.event = None
        self.setWindowTitle("Add event")
        self.setModal(True)
        self.setMinimumWidth(440)

        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Enter event title")
        self.title_input.setMaxLength(MAX_TITLE)

        self.all_day_check = QCheckBox("All day")
        self.start_input = make_date_time_edit(datetime(day.year, day.month, day.day, 9, 0))
        self.end_input = make_date_time_edit(datetime(day.year, day.month, day.day, 10, 0))
        self.repeat_input = QComboBox()
        self.repeat_input.addItems(REPEATS)
        self.all_day_check.toggled.connect(self.on_all_day_toggled)

        self.error_label = QLabel("")
        self.error_label.setObjectName("error")
        self.error_label.setWordWrap(True)

        form = QFormLayout()
        form.addRow("Title", self.title_input)
        form.addRow("", self.all_day_check)
        form.addRow("Starts", self.start_input)
        form.addRow("Ends", self.end_input)
        form.addRow("Repeat", self.repeat_input)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.error_label)
        layout.addLayout(build_buttons(self, self.on_create))

    def on_all_day_toggled(self, checked):
        """All-day events only need dates, so hide the time part."""
        display = DATE_FORMAT if checked else DATE_TIME_FORMAT
        self.start_input.setDisplayFormat(display)
        self.end_input.setDisplayFormat(display)

    def on_create(self):
        start = to_pydatetime(self.start_input.dateTime())
        end = to_pydatetime(self.end_input.dateTime())
        all_day = self.all_day_check.isChecked()
        if all_day:
            start = datetime(start.year, start.month, start.day, 0, 0)
            end = datetime(end.year, end.month, end.day, 23, 59)
        try:
            self.event = Event(
                title=self.title_input.text(),
                start=start,
                end=end,
                all_day=all_day,
                repeat=self.repeat_input.currentText(),
            )
        except ValueError as exc:
            self.error_label.setText(str(exc))
            return
        self.accept()
