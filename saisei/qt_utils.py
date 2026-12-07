"""qt_utils.py - small converters between Python and Qt date/time types."""

from datetime import date, datetime

from PyQt6.QtCore import QDate, QDateTime, Qt, QTime
from PyQt6.QtGui import QPainter, QPainterPath, QPixmap


def to_qdate(value):
    return QDate(value.year, value.month, value.day)


def to_qdatetime(value):
    return QDateTime(to_qdate(value), QTime(value.hour, value.minute))


def to_pydate(qdate):
    return date(qdate.year(), qdate.month(), qdate.day())


def to_pydatetime(qdatetime):
    d, t = qdatetime.date(), qdatetime.time()
    return datetime(d.year(), d.month(), d.day(), t.hour(), t.minute())


def rounded_pixmap(path, width, height, radius):
    """Load an image, crop it to fill width x height, and round its corners.
    Returns None if the file cannot be read as an image."""
    source = QPixmap(path)
    if source.isNull():
        return None
    scaled = source.scaled(width, height, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                           Qt.TransformationMode.SmoothTransformation)
    left = (scaled.width() - width) // 2
    top = (scaled.height() - height) // 2
    cropped = scaled.copy(left, top, width, height)

    result = QPixmap(width, height)
    result.fill(Qt.GlobalColor.transparent)
    painter = QPainter(result)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    clip = QPainterPath()
    clip.addRoundedRect(0.0, 0.0, float(width), float(height), float(radius), float(radius))
    painter.setClipPath(clip)
    painter.drawPixmap(0, 0, cropped)
    painter.end()
    return result
