"""tasks_page.py - the to-do list as a stack of rounded cards."""

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QMessageBox, QPushButton, QScrollArea,
                             QVBoxLayout, QWidget)

from dialogs import TaskDialog
from storage import StorageError
from task_card import TaskCard


def clear_layout(layout):
    """Remove (and delete) every widget in a layout."""
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()


class TasksPage(QWidget):
    def __init__(self, user):
        super().__init__()
        self._user = user

        title = QLabel("Tasks")
        title.setObjectName("title")
        pill = QLabel("By priority")
        pill.setObjectName("pill_label")
        header = QHBoxLayout()
        header.addWidget(title)
        header.addStretch()
        header.addWidget(pill)

        self.alert_label = QLabel("")
        self.alert_label.setObjectName("alert")
        self.alert_label.hide()

        self.list_body = QWidget()
        self.list_layout = QVBoxLayout(self.list_body)
        self.list_layout.setContentsMargins(0, 0, 6, 0)
        self.list_layout.setSpacing(12)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.list_body)

        self.empty_label = QLabel("Nothing to do right now. Tap + to add a task.")
        self.empty_label.setObjectName("muted")

        self.status_label = QLabel("")
        self.status_label.setObjectName("muted")
        self.add_button = QPushButton("+")
        self.add_button.setObjectName("fab")
        self.add_button.setToolTip("Add task")
        footer = QHBoxLayout()
        footer.addWidget(self.status_label, 1)
        footer.addWidget(self.add_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 20, 26, 20)
        layout.setSpacing(12)
        layout.addLayout(header)
        layout.addWidget(self.alert_label)
        layout.addWidget(self.scroll, 1)
        layout.addWidget(self.empty_label)
        layout.addLayout(footer)

        self.add_button.clicked.connect(self.on_add)

        # keep the "time left" text current while the app stays open
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.start(60_000)

        self.refresh()

    def refresh(self):
        clear_layout(self.list_layout)
        tasks = self._user.pending_tasks()
        for task in tasks:
            card = TaskCard(task)
            card.action_clicked.connect(self.on_done)
            card.delete_clicked.connect(self.on_delete)
            self.list_layout.addWidget(card)
        self.list_layout.addStretch()

        due_soon = [t for t in tasks if t.is_due_soon()]
        if due_soon:
            self.alert_label.setText(
                f"Heads up: {len(due_soon)} task(s) overdue or due within 24 hours.")
            self.alert_label.show()
        else:
            self.alert_label.hide()

        self.scroll.setVisible(bool(tasks))
        self.empty_label.setVisible(not tasks)

    def _run(self, action, success_message):
        """Run a data change; show an error box if saving fails."""
        try:
            action()
        except StorageError as exc:
            QMessageBox.critical(self, "Could not save", str(exc))
            return
        self.status_label.setText(success_message)
        self.refresh()

    def on_add(self):
        dialog = TaskDialog(self)
        if dialog.exec() and dialog.task is not None:
            task = dialog.task
            self._run(lambda: self._user.add_task(task), f'Task "{task.title}" created.')

    def on_done(self, task_id):
        self._run(lambda: self._user.complete_task(task_id),
                  "Nice work! The task moved to your archive.")

    def on_delete(self, task_id):
        answer = QMessageBox.question(
            self, "Delete task", "Delete this task?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes:
            self._run(lambda: self._user.delete_task(task_id), "Task deleted.")
