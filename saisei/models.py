"""
models.py - object-oriented domain model for Saisei.

    CalendarItem (abstract base class)
        |-- Task   : something to do, with a priority and an optional deadline
        |-- Event  : something that happens at a set time, optionally repeating

The GUI never edits these objects' internal data directly; it goes through
validated properties and methods, so bad data is rejected in one place.
"""

import secrets
from abc import ABC, abstractmethod
from datetime import date, datetime, timedelta

from colors import DEFAULT_ACCENT, is_valid_hex

YEAR = 2026                      # prototype scope: 2026 only
MAX_TITLE = 60
MAX_DESCRIPTION = 200

PRIORITIES = ("High", "Medium", "Low", "None")
PRIORITY_RANK = {"High": 0, "Medium": 1, "Low": 2, "None": 3}
PRIORITY_TAG = {"High": "[HIGH]", "Medium": "[MED]", "Low": "[LOW]", "None": "[---]"}
REPEATS = ("Never", "Every day", "Every week", "Every month", "Every year")

MAX_NAME = 30
GRADE_LEVELS = ("Not set", "Grade 7", "Grade 8", "Grade 9", "Grade 10", "Grade 11", "Grade 12",
                "1st year", "2nd year", "3rd year", "4th year", "5th year", "Other")


# ----------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------
def ensure_in_year(value, label):
    """Raise ValueError unless the date/datetime falls inside YEAR."""
    if value.year != YEAR:
        raise ValueError(f"{label} must be in {YEAR}. This prototype only supports {YEAR}.")


def parse_datetime(text):
    """Turn an ISO string from the save file into a datetime (None stays None)."""
    if not text:
        return None
    try:
        return datetime.fromisoformat(text)
    except (TypeError, ValueError):
        raise ValueError(f"Invalid date/time value: {text!r}")


def format_datetime(dt):
    return dt.strftime("%m/%d/%Y %I:%M %p")


def format_time(dt):
    return dt.strftime("%I:%M %p").lstrip("0")


def ordinal(number):
    if 10 <= number % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


def format_friendly(dt):
    """Example: Saturday Jul 25th, 9:00 AM"""
    return f"{dt:%A %b} {ordinal(dt.day)}, {format_time(dt)}"


def time_left_text(deadline, now=None):
    """Human-friendly time until (or since) a deadline."""
    now = now or datetime.now()
    seconds = int((deadline - now).total_seconds())
    late = seconds < 0
    seconds = abs(seconds)
    days, remainder = divmod(seconds, 86400)
    hours, minutes = remainder // 3600, (remainder % 3600) // 60
    if days >= 1:
        text = f"{days} day{'s' if days != 1 else ''}"
    elif hours >= 1:
        text = f"{hours} hr{'s' if hours != 1 else ''}"
    else:
        text = f"{max(minutes, 1)} min"
    return f"overdue by {text}" if late else f"in {text}"


# ----------------------------------------------------------------------
# Abstract base class
# ----------------------------------------------------------------------
class CalendarItem(ABC):
    """Anything that can appear on a day in Saisei (a task or an event)."""

    def __init__(self, title, item_id=None):
        self._item_id = item_id or secrets.token_hex(4)
        self._title = ""
        self.title = title                      # goes through the validating setter

    @property
    def item_id(self):
        return self._item_id

    @property
    def title(self):
        return self._title

    @title.setter
    def title(self, value):
        value = (value or "").strip()
        if not value:
            raise ValueError("The title cannot be empty.")
        if len(value) > MAX_TITLE:
            raise ValueError(f"The title must be {MAX_TITLE} characters or fewer.")
        self._title = value

    @abstractmethod
    def occurs_on(self, day):
        """Return True if this item should appear on the given date."""

    @abstractmethod
    def describe(self, day=None):
        """Return a one-line description for lists in the GUI."""

    @abstractmethod
    def to_dict(self):
        """Return a JSON-friendly dictionary for saving."""


# ----------------------------------------------------------------------
# Task
# ----------------------------------------------------------------------
class Task(CalendarItem):
    def __init__(self, name, description="", priority="None", deadline=None,
                 done=False, item_id=None, created=None, completed_at=None):
        super().__init__(name, item_id)
        self._description = ""
        self._priority = "None"
        self._deadline = None
        self.description = description
        self.priority = priority
        self.deadline = deadline
        self._done = bool(done)
        self._completed_at = completed_at if self._done else None
        self._created = created or datetime.now().isoformat(timespec="seconds")

    # --- validated attributes -----------------------------------------
    @property
    def description(self):
        return self._description

    @description.setter
    def description(self, value):
        value = (value or "").strip()
        if len(value) > MAX_DESCRIPTION:
            raise ValueError(f"The description must be {MAX_DESCRIPTION} characters or fewer.")
        self._description = value

    @property
    def priority(self):
        return self._priority

    @priority.setter
    def priority(self, value):
        if value not in PRIORITIES:
            raise ValueError("Priority must be High, Medium, Low or None.")
        self._priority = value

    @property
    def deadline(self):
        return self._deadline

    @deadline.setter
    def deadline(self, value):
        if value is not None:
            ensure_in_year(value, "The deadline")
        self._deadline = value

    @property
    def done(self):
        return self._done

    @property
    def created(self):
        return self._created

    @property
    def completed_at(self):
        """ISO time the task was finished (None while it is still pending)."""
        return self._completed_at

    # --- behaviour -----------------------------------------------------
    def mark_done(self, when=None):
        self._done = True
        self._completed_at = when or datetime.now().isoformat(timespec="seconds")

    def mark_pending(self):
        self._done = False
        self._completed_at = None

    def sort_key(self):
        """High -> Medium -> Low -> None; earliest deadline first inside a priority."""
        return (PRIORITY_RANK[self._priority], self._deadline or datetime.max, self._created)

    def is_overdue(self, now=None):
        return (not self._done and self._deadline is not None
                and self._deadline < (now or datetime.now()))

    def is_due_soon(self, hours=24, now=None):
        """True when the task is overdue or due within `hours` hours."""
        now = now or datetime.now()
        return (not self._done and self._deadline is not None
                and self._deadline - now < timedelta(hours=hours))

    def occurs_on(self, day):
        return (not self._done and self._deadline is not None
                and self._deadline.date() == day)

    def describe(self, day=None):
        text = f"{PRIORITY_TAG[self._priority]} {self._title}"
        if self._deadline:
            text += f"  (due {format_time(self._deadline)})"
        return text

    def to_dict(self):
        return {
            "id": self._item_id,
            "name": self._title,
            "description": self._description,
            "priority": self._priority,
            "deadline": self._deadline.isoformat() if self._deadline else None,
            "done": self._done,
            "created": self._created,
            "completed_at": self._completed_at,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            name=data["name"],
            description=data.get("description", ""),
            priority=data.get("priority", "None"),
            deadline=parse_datetime(data.get("deadline")),
            done=data.get("done", False),
            item_id=data.get("id"),
            created=data.get("created"),
            completed_at=data.get("completed_at"),
        )


# ----------------------------------------------------------------------
# Event
# ----------------------------------------------------------------------
class Event(CalendarItem):
    def __init__(self, title, start, end, all_day=False, repeat="Never", item_id=None):
        super().__init__(title, item_id)
        if repeat not in REPEATS:
            raise ValueError("Please choose a valid repeat option.")
        ensure_in_year(start, "The start")
        ensure_in_year(end, "The end")
        if all_day:
            if end.date() < start.date():
                raise ValueError("The end date cannot be before the start date.")
        elif end <= start:
            raise ValueError("The event must end after it starts.")
        self._all_day = bool(all_day)
        self._start = start
        self._end = end
        self._repeat = repeat

    @property
    def start(self):
        return self._start

    @property
    def end(self):
        return self._end

    @property
    def all_day(self):
        return self._all_day

    @property
    def repeat(self):
        return self._repeat

    @property
    def span_days(self):
        """How many days after the start date the event runs (0 = single day)."""
        return (self._end.date() - self._start.date()).days

    def sort_key(self):
        return (not self._all_day, self._start.time())

    def _repeat_matches(self, candidate):
        origin = self._start.date()
        if candidate < origin:
            return False
        if self._repeat == "Never":
            return candidate == origin
        if self._repeat == "Every day":
            return True
        if self._repeat == "Every week":
            return (candidate - origin).days % 7 == 0
        if self._repeat == "Every month":
            return candidate.day == origin.day
        if self._repeat == "Every year":
            return (candidate.month, candidate.day) == (origin.month, origin.day)
        return False

    def occurrence_start(self, day):
        """The start date of the occurrence that covers `day`, or None."""
        for back in range(self.span_days + 1):
            candidate = day - timedelta(days=back)
            if self._repeat_matches(candidate):
                return candidate
        return None

    def occurs_on(self, day):
        return self.occurrence_start(day) is not None

    def describe(self, day=None):
        if self._all_day:
            when = "All day"
        else:
            first = self.occurrence_start(day) if day else None
            first = first or self._start.date()
            last = first + timedelta(days=self.span_days)
            if self.span_days == 0:
                when = f"{format_time(self._start)} - {format_time(self._end)}"
            elif day == first:
                when = f"Starts {format_time(self._start)}"
            elif day == last:
                when = f"Ends {format_time(self._end)}"
            else:
                when = "Continues"
        text = f"{when}   {self._title}"
        if self._repeat != "Never":
            text += f"   (repeats: {self._repeat.lower()})"
        return text

    def to_dict(self):
        return {
            "id": self._item_id,
            "title": self._title,
            "all_day": self._all_day,
            "start": self._start.isoformat(),
            "end": self._end.isoformat(),
            "repeat": self._repeat,
        }

    @classmethod
    def from_dict(cls, data):
        start = parse_datetime(data["start"])
        end = parse_datetime(data["end"])
        if start is None or end is None:
            raise ValueError("Event is missing its start or end.")
        return cls(
            title=data["title"],
            start=start,
            end=end,
            all_day=data.get("all_day", False),
            repeat=data.get("repeat", "Never"),
            item_id=data.get("id"),
        )


# ----------------------------------------------------------------------
# Profile
# ----------------------------------------------------------------------
class Profile:
    """The user's editable profile: display name, year level, birthday, photo, accent."""

    def __init__(self, display_name, grade="Not set", birthday=None, avatar=None,
                 accent=DEFAULT_ACCENT):
        self._display_name = ""
        self._grade = "Not set"
        self._birthday = None
        self._avatar = None
        self._accent = DEFAULT_ACCENT
        self.display_name = display_name
        self.grade = grade
        self.birthday = birthday
        self.avatar = avatar
        self.accent = accent

    @property
    def display_name(self):
        return self._display_name

    @display_name.setter
    def display_name(self, value):
        value = (value or "").strip()
        if not value:
            raise ValueError("Your name cannot be empty.")
        if len(value) > MAX_NAME:
            raise ValueError(f"Your name must be {MAX_NAME} characters or fewer.")
        self._display_name = value

    @property
    def grade(self):
        return self._grade

    @grade.setter
    def grade(self, value):
        if value not in GRADE_LEVELS:
            raise ValueError("Please choose a year level from the list.")
        self._grade = value

    @property
    def birthday(self):
        return self._birthday

    @birthday.setter
    def birthday(self, value):
        if value is not None:
            if value > date.today():
                raise ValueError("Your birthday cannot be in the future.")
            if value < date(1900, 1, 1):
                raise ValueError("Please enter a birthday after 1900.")
        self._birthday = value

    @property
    def avatar(self):
        """File name (not a full path) of the profile picture, or None."""
        return self._avatar

    @avatar.setter
    def avatar(self, value):
        if value is not None and (not isinstance(value, str) or "/" in value or "\\" in value):
            raise ValueError("Invalid picture file name.")
        self._avatar = value

    @property
    def accent(self):
        return self._accent

    @accent.setter
    def accent(self, value):
        if not is_valid_hex(value):
            raise ValueError("Invalid accent color.")
        self._accent = value

    def to_dict(self):
        return {
            "display_name": self._display_name,
            "grade": self._grade,
            "birthday": self._birthday.isoformat() if self._birthday else None,
            "avatar": self._avatar,
            "accent": self._accent,
        }

    @classmethod
    def from_dict(cls, data):
        birthday = data.get("birthday")
        return cls(
            display_name=data["display_name"],
            grade=data.get("grade", "Not set"),
            birthday=date.fromisoformat(birthday) if birthday else None,
            avatar=data.get("avatar"),
            accent=data.get("accent", DEFAULT_ACCENT),
        )
