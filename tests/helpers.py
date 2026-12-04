import os
import tempfile
import unittest
from datetime import date, timedelta

from chams.db import seed, user

PATIENT_A, PATIENT_B, DR_CHEN, DR_HADDAD, RECEPTION_PILOT, RECEPTION_C3 = 1, 2, 3, 4, 5, 6


def next_monday():
    d = date.today() + timedelta(days=1)
    return (d + timedelta(days=(7 - d.weekday()) % 7)).isoformat()


class DbTest(unittest.TestCase):
    """Each test gets a fresh, seeded database file (threads need a real file, not :memory:)."""

    def setUp(self):
        fd, self.db = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        seed(self.db)
        self.day = next_monday()

    def tearDown(self):
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.db + suffix)
            except FileNotFoundError:
                pass

    def u(self, user_id):
        return user(self.db, user_id)
