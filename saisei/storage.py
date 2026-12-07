"""
storage.py - JSON storage layer for Saisei (no GUI code here).

Storage  : reads/writes the save file, creates accounts, checks passwords.
UserData : one logged-in user's tasks, events and profile, with create/read/
           update/delete methods. Every change is saved immediately; if saving
           fails the in-memory change is undone so the screen never disagrees
           with the file.

Finished tasks are not deleted: they stay in the same list with done=True and
a completed_at time, and the "Archive" screen simply shows those.
"""

import hashlib
import hmac
import json
import os
import re
import secrets
import shutil

from models import Event, Profile, Task

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "saisei_data.json")
AVATAR_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp")
MAX_AVATAR_BYTES = 5 * 1024 * 1024


class StorageError(Exception):
    """Raised with a user-friendly message when storage or login fails."""


def _hash_password(password, salt_hex):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 100_000
    ).hex()


# ----------------------------------------------------------------------
# Storage
# ----------------------------------------------------------------------
class Storage:
    def __init__(self, path=DATA_FILE):
        self._path = path
        self.load_warning = None
        self._data = self._load()

    @property
    def path(self):
        return self._path

    def _load(self):
        if not os.path.exists(self._path):
            return {"users": {}}
        try:
            with open(self._path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict) or not isinstance(data.get("users"), dict):
                raise ValueError("unexpected file structure")
            return data
        except (OSError, ValueError):
            note = ""
            try:
                os.replace(self._path, self._path + ".bak")
                note = f" The old file was kept as {os.path.basename(self._path)}.bak."
            except OSError:
                pass
            self.load_warning = "The save file could not be read, so a new one was started." + note
            return {"users": {}}

    def _write(self):
        tmp = self._path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2)
            os.replace(tmp, self._path)
        except (OSError, TypeError, ValueError) as exc:
            raise StorageError(f"Could not save your data ({exc}).") from exc

    # --- accounts ------------------------------------------------------
    def register(self, username, password):
        name = username.strip().lower()
        if not re.fullmatch(r"[a-z0-9_]{3,20}", name):
            raise StorageError("Username must be 3-20 letters, numbers or underscores.")
        if len(password) < 4:
            raise StorageError("Password must be at least 4 characters.")
        if name in self._data["users"]:
            raise StorageError("That username is already taken.")
        salt = secrets.token_hex(16)
        self._data["users"][name] = {
            "salt": salt,
            "password": _hash_password(password, salt),
            "profile": Profile(name).to_dict(),
            "tasks": [],
            "events": [],
        }
        try:
            self._write()
        except StorageError:
            del self._data["users"][name]
            raise

    def authenticate(self, username, password):
        name = username.strip().lower()
        record = self._data["users"].get(name)
        if not isinstance(record, dict):
            raise StorageError("Wrong username or password.")
        try:
            expected = record["password"]
            actual = _hash_password(password, record["salt"])
        except (KeyError, TypeError, ValueError):
            raise StorageError("This account's record is damaged.")
        if not hmac.compare_digest(expected, actual):
            raise StorageError("Wrong username or password.")

        tasks, events, skipped = [], [], 0
        for raw in self._as_list(record.get("tasks")):
            try:
                tasks.append(Task.from_dict(raw))
            except (KeyError, TypeError, ValueError, AttributeError):
                skipped += 1
        for raw in self._as_list(record.get("events")):
            try:
                events.append(Event.from_dict(raw))
            except (KeyError, TypeError, ValueError, AttributeError):
                skipped += 1
        try:
            profile = Profile.from_dict(record["profile"])
        except (KeyError, TypeError, ValueError, AttributeError):
            profile = Profile(name)        # older accounts or a damaged profile
        return UserData(name, self, tasks, events, profile, skipped)

    @staticmethod
    def _as_list(value):
        return value if isinstance(value, list) else []

    def save_user(self, username, tasks, events, profile):
        record = self._data["users"].get(username)
        if record is None:
            raise StorageError("This account no longer exists.")
        record["tasks"] = [t.to_dict() for t in tasks]
        record["events"] = [e.to_dict() for e in events]
        record["profile"] = profile.to_dict()
        self._write()


# ----------------------------------------------------------------------
# UserData  (CRUD for one user)
# ----------------------------------------------------------------------
class UserData:
    def __init__(self, username, storage, tasks, events, profile, skipped_records=0):
        self._username = username
        self._storage = storage
        self._tasks = list(tasks)
        self._events = list(events)
        self._profile = profile
        self.skipped_records = skipped_records

    @property
    def username(self):
        return self._username

    @property
    def profile(self):
        return self._profile

    @property
    def storage_path(self):
        return self._storage.path

    def _commit(self):
        self._storage.save_user(self._username, self._tasks, self._events, self._profile)

    @staticmethod
    def _find(items, item_id):
        for index, item in enumerate(items):
            if item.item_id == item_id:
                return index, item
        raise StorageError("That item no longer exists.")

    # --- tasks ---------------------------------------------------------
    def pending_tasks(self):
        return sorted((t for t in self._tasks if not t.done), key=Task.sort_key)

    def completed_count(self):
        return sum(1 for t in self._tasks if t.done)

    def add_task(self, task):
        self._tasks.append(task)
        try:
            self._commit()
        except StorageError:
            self._tasks.remove(task)
            raise

    def complete_task(self, item_id):
        """Mark a task done. It moves to the archive (newest first)."""
        _, task = self._find(self._tasks, item_id)
        task.mark_done()
        try:
            self._commit()
        except StorageError:
            task.mark_pending()
            raise

    def delete_task(self, item_id):
        index, task = self._find(self._tasks, item_id)
        del self._tasks[index]
        try:
            self._commit()
        except StorageError:
            self._tasks.insert(index, task)
            raise

    def tasks_due_on(self, day):
        return [t for t in self.pending_tasks() if t.occurs_on(day)]

    # --- archive (finished tasks) -------------------------------------
    def archived_tasks(self):
        done = [t for t in self._tasks if t.done]
        return sorted(done, key=lambda t: t.completed_at or t.created, reverse=True)

    def restore_task(self, item_id):
        """Move a finished task back to the to-do list."""
        _, task = self._find(self._tasks, item_id)
        previous = task.completed_at
        task.mark_pending()
        try:
            self._commit()
        except StorageError:
            task.mark_done(previous)
            raise

    def clear_archive(self):
        previous = list(self._tasks)
        self._tasks = [t for t in self._tasks if not t.done]
        try:
            self._commit()
        except StorageError:
            self._tasks = previous
            raise

    # --- events --------------------------------------------------------
    def add_event(self, event):
        self._events.append(event)
        try:
            self._commit()
        except StorageError:
            self._events.remove(event)
            raise

    def delete_event(self, item_id):
        index, event = self._find(self._events, item_id)
        del self._events[index]
        try:
            self._commit()
        except StorageError:
            self._events.insert(index, event)
            raise

    def events_on(self, day):
        return sorted((e for e in self._events if e.occurs_on(day)), key=Event.sort_key)

    def has_items_on(self, day):
        return bool(self.events_on(day) or self.tasks_due_on(day))

    # --- profile -------------------------------------------------------
    def _candidate(self, **changes):
        """A copy of the profile with some values changed (validated on creation)."""
        p = self._profile
        values = {"display_name": p.display_name, "grade": p.grade, "birthday": p.birthday,
                  "avatar": p.avatar, "accent": p.accent}
        values.update(changes)
        return Profile(**values)

    def _swap_profile(self, candidate):
        previous = self._profile
        self._profile = candidate
        try:
            self._commit()
        except StorageError:
            self._profile = previous
            raise

    def update_profile(self, display_name, grade, birthday):
        """Raises ValueError for invalid values, StorageError if saving fails."""
        self._swap_profile(self._candidate(display_name=display_name, grade=grade,
                                           birthday=birthday))

    def set_accent(self, accent):
        self._swap_profile(self._candidate(accent=accent))

    @property
    def avatar_path(self):
        if not self._profile.avatar:
            return None
        path = os.path.join(self._avatar_folder(), self._profile.avatar)
        return path if os.path.exists(path) else None

    def _avatar_folder(self):
        return os.path.join(os.path.dirname(os.path.abspath(self._storage.path)), "avatars")

    def set_avatar(self, source_path):
        """Copy a chosen image into the app's avatars folder and use it as the profile picture."""
        extension = os.path.splitext(source_path)[1].lower()
        if extension not in AVATAR_EXTENSIONS:
            raise StorageError("Please choose a PNG, JPG, GIF, BMP or WEBP image.")
        try:
            size = os.path.getsize(source_path)
        except OSError:
            raise StorageError("That image could not be read.")
        if size > MAX_AVATAR_BYTES:
            raise StorageError("That image is too large (the limit is 5 MB).")

        filename = f"{self._username}{extension}"
        target = os.path.join(self._avatar_folder(), filename)
        try:
            os.makedirs(self._avatar_folder(), exist_ok=True)
            if os.path.abspath(source_path) != os.path.abspath(target):
                shutil.copyfile(source_path, target)
        except OSError as exc:
            raise StorageError(f"Could not save the picture ({exc}).") from exc

        old_name = self._profile.avatar
        self._swap_profile(self._candidate(avatar=filename))
        if old_name and old_name != filename:        # tidy up a picture with another extension
            try:
                os.remove(os.path.join(self._avatar_folder(), old_name))
            except OSError:
                pass
