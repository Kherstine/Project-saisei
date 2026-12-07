"""archive_page.py - finished tasks live here; restore them or delete them for good."""

from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QMessageBox, QPushButton, QScrollArea,
                             QVBoxLayout, QWidget)

from storage import StorageError
from task_card import TaskCard
from tasks_page import clear_layout


class ArchivePage(QWidget):
    def __init__(self, user):
        super().__init__()
        self._user = user

        title = QLabel("Archive")
        title.setObjectName("title")
        self.clear_button = QPushButton("Clear archive")
        self.clear_button.setObjectName("danger")
        header = QHBoxLayout()
        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.clear_button)

        subtitle = QLabel("Finished tasks are kept here. Restore one, or delete it for good.")
        subtitle.setObjectName("muted")

        self.list_body = QWidget()
        self.list_layout = QVBoxLayout(self.list_body)
        self.list_layout.setContentsMargins(0, 0, 6, 0)
        self.list_layout.setSpacing(12)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.list_body)

        self.empty_label = QLabel("Nothing here yet. Tasks you finish will show up in this archive.")
        self.empty_label.setObjectName("muted")
        self.status_label = QLabel("")
        self.status_label.setObjectName("muted")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 20, 26, 20)
        layout.setSpacing(12)
        layout.addLayout(header)
        layout.addWidget(subtitle)
        layout.addWidget(self.scroll, 1)
        layout.addWidget(self.empty_label)
        layout.addWidget(self.status_label)

        self.clear_button.clicked.connect(self.on_clear)
        self.refresh()

    def refresh(self):
        clear_layout(self.list_layout)
        tasks = self._user.archived_tasks()
        for task in tasks:
            card = TaskCard(task, archived=True)
            card.action_clicked.connect(self.on_restore)
            card.delete_clicked.connect(self.on_delete)
            self.list_layout.addWidget(card)
        self.list_layout.addStretch()
        self.scroll.setVisible(bool(tasks))
        self.empty_label.setVisible(not tasks)
        self.clear_button.setEnabled(bool(tasks))

    def _run(self, action, success_message):
        try:
            action()
        except StorageError as exc:
            QMessageBox.critical(self, "Could not save", str(exc))
            return
        self.status_label.setText(success_message)
        self.refresh()

    def _confirm(self, title, text):
        answer = QMessageBox.question(
            self, title, text,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        return answer == QMessageBox.StandardButton.Yes

    def on_restore(self, task_id):
        self._run(lambda: self._user.restore_task(task_id), "Task moved back to your to-do list.")

    def on_delete(self, task_id):
        if self._confirm("Delete task", "Delete this task for good?"):
            self._run(lambda: self._user.delete_task(task_id), "Task deleted.")

    def on_clear(self):
        if self._confirm("Clear archive", "Delete every finished task for good?"):
            self._run(self._user.clear_archive, "Archive cleared.")
