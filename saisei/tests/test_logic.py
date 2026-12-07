"""
Unit tests for the non-GUI logic (models.py and storage.py).
Run from the project folder:   python -m unittest discover -s tests -v
"""

import os
import sys
import tempfile
import unittest
from datetime import date, datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from colors import make_theme                      # noqa: E402
from models import Event, Profile, Task            # noqa: E402
from storage import Storage, StorageError            # noqa: E402


class TaskTests(unittest.TestCase):
    def test_priority_order_then_deadline(self):
        tasks = [
            Task("none-task"),
            Task("low", priority="Low"),
            Task("high-late", priority="High", deadline=datetime(2026, 12, 20, 9, 0)),
            Task("high-early", priority="High", deadline=datetime(2026, 12, 5, 9, 0)),
            Task("medium", priority="Medium"),
        ]
        names = [t.title for t in sorted(tasks, key=Task.sort_key)]
        self.assertEqual(names, ["high-early", "high-late", "medium", "low", "none-task"])

    def test_empty_name_rejected(self):
        with self.assertRaises(ValueError):
            Task("   ")

    def test_invalid_priority_rejected(self):
        with self.assertRaises(ValueError):
            Task("x", priority="Urgent")

    def test_deadline_outside_2026_rejected(self):
        with self.assertRaises(ValueError):
            Task("x", deadline=datetime(2027, 1, 1, 8, 0))

    def test_round_trip_dict(self):
        original = Task("Essay", "ch. 3", "High", datetime(2026, 12, 1, 23, 59))
        clone = Task.from_dict(original.to_dict())
        self.assertEqual(clone.to_dict(), original.to_dict())


class EventTests(unittest.TestCase):
    def test_end_before_start_rejected(self):
        with self.assertRaises(ValueError):
            Event("Bad", datetime(2026, 5, 1, 10, 0), datetime(2026, 5, 1, 9, 0))

    def test_all_day_multi_day(self):
        ev = Event("Trip", datetime(2026, 5, 1), datetime(2026, 5, 3, 23, 59), all_day=True)
        self.assertTrue(ev.occurs_on(date(2026, 5, 2)))
        self.assertFalse(ev.occurs_on(date(2026, 5, 4)))

    def test_weekly_repeat(self):
        ev = Event("Class", datetime(2026, 11, 2, 9, 0), datetime(2026, 11, 2, 10, 0),
                   repeat="Every week")
        self.assertTrue(ev.occurs_on(date(2026, 11, 9)))
        self.assertFalse(ev.occurs_on(date(2026, 11, 10)))
        self.assertFalse(ev.occurs_on(date(2026, 10, 26)))   # before it starts

    def test_monthly_repeat(self):
        ev = Event("Rent", datetime(2026, 1, 15, 8, 0), datetime(2026, 1, 15, 9, 0),
                   repeat="Every month")
        self.assertTrue(ev.occurs_on(date(2026, 6, 15)))
        self.assertFalse(ev.occurs_on(date(2026, 6, 16)))


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "data.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_register_and_login(self):
        store = Storage(self.path)
        store.register("Monique", "secret")
        self.assertEqual(store.authenticate("monique", "secret").username, "monique")

    def test_duplicate_username_rejected(self):
        store = Storage(self.path)
        store.register("sam", "1234")
        with self.assertRaises(StorageError):
            store.register("SAM", "5678")

    def test_wrong_password_rejected(self):
        store = Storage(self.path)
        store.register("sam", "1234")
        with self.assertRaises(StorageError):
            store.authenticate("sam", "nope")

    def test_data_persists_between_runs(self):
        store = Storage(self.path)
        store.register("sam", "1234")
        user = store.authenticate("sam", "1234")
        user.add_task(Task("Persist me", priority="Low"))
        user.add_event(Event("Exam", datetime(2026, 12, 3, 9, 0), datetime(2026, 12, 3, 11, 0)))
        again = Storage(self.path).authenticate("sam", "1234")
        self.assertEqual([t.title for t in again.pending_tasks()], ["Persist me"])
        self.assertEqual(len(again.events_on(date(2026, 12, 3))), 1)

    def test_complete_and_delete_task(self):
        store = Storage(self.path)
        store.register("sam", "1234")
        user = store.authenticate("sam", "1234")
        task = Task("Do it")
        user.add_task(task)
        user.complete_task(task.item_id)
        self.assertEqual(user.pending_tasks(), [])
        self.assertEqual(user.completed_count(), 1)
        user.delete_task(task.item_id)
        self.assertEqual(user.completed_count(), 0)

    def test_corrupt_file_is_recovered(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{ not valid json")
        store = Storage(self.path)
        self.assertIsNotNone(store.load_warning)
        store.register("sam", "1234")           # still usable afterwards

    def test_failed_save_rolls_back(self):
        store = Storage(self.path)
        store.register("sam", "1234")
        user = store.authenticate("sam", "1234")
        store.save_user = lambda *a, **k: (_ for _ in ()).throw(StorageError("disk full"))
        with self.assertRaises(StorageError):
            user.add_task(Task("Will not stick"))
        self.assertEqual(user.pending_tasks(), [])


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        store = Storage(os.path.join(self.tmp.name, "data.json"))
        store.register("sam", "1234")
        self.store = store
        self.user = store.authenticate("sam", "1234")

    def tearDown(self):
        self.tmp.cleanup()

    def test_finished_task_moves_to_archive_with_time(self):
        task = Task("Quiz")
        self.user.add_task(task)
        self.user.complete_task(task.item_id)
        self.assertEqual(self.user.pending_tasks(), [])
        archived = self.user.archived_tasks()
        self.assertEqual([t.title for t in archived], ["Quiz"])
        self.assertIsNotNone(archived[0].completed_at)

    def test_restore_returns_task_to_list(self):
        task = Task("Quiz")
        self.user.add_task(task)
        self.user.complete_task(task.item_id)
        self.user.restore_task(task.item_id)
        self.assertEqual([t.title for t in self.user.pending_tasks()], ["Quiz"])
        self.assertEqual(self.user.archived_tasks(), [])

    def test_clear_archive_keeps_pending_tasks(self):
        done, pending = Task("Done"), Task("Pending")
        self.user.add_task(done)
        self.user.add_task(pending)
        self.user.complete_task(done.item_id)
        self.user.clear_archive()
        self.assertEqual(self.user.archived_tasks(), [])
        self.assertEqual([t.title for t in self.user.pending_tasks()], ["Pending"])

    def test_archive_survives_restart(self):
        task = Task("Kept")
        self.user.add_task(task)
        self.user.complete_task(task.item_id)
        again = Storage(self.store.path).authenticate("sam", "1234")
        self.assertEqual([t.title for t in again.archived_tasks()], ["Kept"])


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        store = Storage(os.path.join(self.tmp.name, "data.json"))
        store.register("sam", "1234")
        self.store = store
        self.user = store.authenticate("sam", "1234")

    def tearDown(self):
        self.tmp.cleanup()

    def test_default_profile_uses_username(self):
        self.assertEqual(self.user.profile.display_name, "sam")

    def test_update_profile_persists(self):
        self.user.update_profile("Sam Cruz", "3rd year", date(2005, 4, 3))
        again = Storage(self.store.path).authenticate("sam", "1234").profile
        self.assertEqual((again.display_name, again.grade, again.birthday),
                         ("Sam Cruz", "3rd year", date(2005, 4, 3)))

    def test_invalid_profile_values_rejected_and_nothing_changes(self):
        with self.assertRaises(ValueError):
            self.user.update_profile("   ", "3rd year", None)
        with self.assertRaises(ValueError):
            self.user.update_profile("Sam", "Grade 99", None)
        with self.assertRaises(ValueError):
            self.user.update_profile("Sam", "3rd year", date(2999, 1, 1))
        self.assertEqual(self.user.profile.display_name, "sam")

    def test_accent_saved_and_validated(self):
        self.user.set_accent("#3b82f6")
        self.assertEqual(Storage(self.store.path).authenticate("sam", "1234").profile.accent,
                         "#3b82f6")
        with self.assertRaises(ValueError):
            self.user.set_accent("blue")

    def test_avatar_copied_and_checked(self):
        picture = os.path.join(self.tmp.name, "me.png")
        with open(picture, "wb") as f:
            f.write(b"not a real image, only the file name matters here")
        self.user.set_avatar(picture)
        self.assertTrue(os.path.exists(self.user.avatar_path))
        notes = os.path.join(self.tmp.name, "notes.txt")
        with open(notes, "w") as f:
            f.write("hi")
        with self.assertRaises(StorageError):
            self.user.set_avatar(notes)

    def test_theme_colors_are_valid_hex(self):
        for value in make_theme("#f4a7b9").values():
            self.assertRegex(value, r"^#[0-9a-f]{6}$")

    def test_old_account_without_profile_still_loads(self):
        self.store._data["users"]["sam"].pop("profile")
        self.assertEqual(self.store.authenticate("sam", "1234").profile.display_name, "sam")


if __name__ == "__main__":
    unittest.main(verbosity=2)
