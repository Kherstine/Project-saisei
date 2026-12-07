"""task_card.py - one rounded card in the task list (or in the archive)."""

from datetime import datetime

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from models import format_friendly, parse_datetime, time_left_text

STAR_COLORS = {"High": "#e5484d", "Medium": "#f5882b", "Low": "#3b82f6", "None": "#9a8f8f"}


class TaskCard(QFrame):
    """Active card: star, text, delete (x) and a check box to mark done.
    Archived card: tick, text, Restore and Delete buttons."""

    action_clicked = pyqtSignal(str)       # check box / Restore  (sends the task id)
    delete_clicked = pyqtSignal(str)

    def __init__(self, task, archived=False):
        super().__init__()
        self.setObjectName("task_card")
        self.setMinimumHeight(86)
        task_id = task.item_id

        star = QLabel("\u2713" if archived else "\u2726")
        star.setObjectName("star")
        star.setFixedSize(52, 52)
        star.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if not archived:
            star.setStyleSheet(f"color: {STAR_COLORS[task.priority]};")

        title = QLabel(task.title)
        title.setObjectName("task_title")
        title.setWordWrap(True)
        if archived:
            title.setStyleSheet("text-decoration: line-through;")

        texts = QVBoxLayout()
        texts.setSpacing(2)
        texts.addWidget(title)
        if task.description:
            sub = QLabel(task.description)
            sub.setObjectName("task_sub")
            sub.setWordWrap(True)
            texts.addWidget(sub)

        meta = QLabel(self._meta_text(task, archived))
        meta.setObjectName("task_meta")
        meta.setWordWrap(True)
        if not archived and task.is_overdue():
            meta.setStyleSheet("color: #b3261e;")
        texts.addWidget(meta)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(14)
        layout.addWidget(star)
        layout.addLayout(texts, 1)

        if archived:
            restore_button = QPushButton("Restore")
            delete_button = QPushButton("Delete")
            delete_button.setObjectName("danger")
            restore_button.clicked.connect(lambda: self.action_clicked.emit(task_id))
            delete_button.clicked.connect(lambda: self.delete_clicked.emit(task_id))
            layout.addWidget(restore_button)
            layout.addWidget(delete_button)
        else:
            delete_button = QPushButton("\u00d7")
            delete_button.setObjectName("icon")
            delete_button.setToolTip("Delete task")
            check_button = QPushButton("\u2713")
            check_button.setObjectName("check")
            check_button.setToolTip("Mark done")
            delete_button.clicked.connect(lambda: self.delete_clicked.emit(task_id))
            check_button.clicked.connect(lambda: self.action_clicked.emit(task_id))
            layout.addWidget(delete_button)
            layout.addWidget(check_button)

    @staticmethod
    def _meta_text(task, archived):
        if archived:
            try:
                finished = parse_datetime(task.completed_at)
            except ValueError:
                finished = None
            return f"Done {format_friendly(finished)}" if finished else "Done"
        parts = []
        if task.priority != "None":
            parts.append(f"{task.priority} priority")
        if task.deadline:
            parts.append(f"{format_friendly(task.deadline)} ({time_left_text(task.deadline, datetime.now())})")
        else:
            parts.append("No deadline")
        return "  \u00b7  ".join(parts)
