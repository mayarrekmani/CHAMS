"""NFR1 and TC2: 100 simultaneous requests for one slot give exactly one booking."""
import threading

from chams.booking import book
from chams.db import Rejected, tx
from tests.helpers import DR_CHEN, PATIENT_A, PATIENT_B, DbTest


class ConcurrencyTest(DbTest):
    def test_tc2_100_simultaneous_requests_one_booking(self):
        slot = f"{self.day}T10:00"
        users = [self.u(PATIENT_A), self.u(PATIENT_B)]
        start = threading.Barrier(100)
        results = []

        def attempt(i):
            start.wait()  # release all 100 threads at the same moment
            try:
                results.append(book(self.db, users[i % 2], DR_CHEN, 1, slot))
            except Rejected:
                results.append(None)

        threads = [threading.Thread(target=attempt, args=(i,)) for i in range(100)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(results), 100)
        self.assertEqual(sum(r is not None for r in results), 1, "exactly one request is confirmed")
        with tx(self.db) as con:
            n = con.execute("SELECT COUNT(*) FROM appointments WHERE slot = ? AND status = 'booked'", (slot,)).fetchone()[0]
        self.assertEqual(n, 1, "no duplicate records exist")

    def test_database_refuses_a_duplicate_even_without_the_app_check(self):
        import sqlite3
        slot = f"{self.day}T10:30"
        book(self.db, self.u(PATIENT_A), DR_CHEN, 1, slot)
        with self.assertRaises(sqlite3.IntegrityError):
            with tx(self.db) as con:
                con.execute("INSERT INTO appointments (patient_id, professional_id, clinic_id, slot, booked_by) "
                            "VALUES (?, ?, 1, ?, ?)", (PATIENT_B, DR_CHEN, slot, PATIENT_B))
