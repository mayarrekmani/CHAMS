"""US4 acceptance criteria and TC3 (online and receptionist requests)."""
import threading

from chams.availability import block_time
from chams.booking import book
from chams.db import Forbidden, Rejected, tx
from chams.reception import schedule
from tests.helpers import DR_CHEN, DR_HADDAD, PATIENT_A, PATIENT_B, RECEPTION_C3, RECEPTION_PILOT, DbTest


class ReceptionTest(DbTest):
    def test_schedule_shows_only_the_receptionists_own_clinic(self):
        book(self.db, self.u(PATIENT_A), DR_CHEN, 1, f"{self.day}T09:00")   # pilot clinic
        book(self.db, self.u(PATIENT_B), DR_CHEN, 3, f"{self.day}T14:00")   # Clinic 3
        pilot = schedule(self.db, self.u(RECEPTION_PILOT), self.day)
        self.assertEqual([a["slot"] for a in pilot], [f"{self.day}T09:00"])

    def test_receptionist_books_for_a_caller_at_own_clinic_only(self):
        self.assertTrue(book(self.db, self.u(RECEPTION_PILOT), DR_HADDAD, 1, f"{self.day}T11:00", PATIENT_B))
        with self.assertRaises(Forbidden):
            book(self.db, self.u(RECEPTION_C3), DR_HADDAD, 1, f"{self.day}T11:30", PATIENT_B)

    def test_conflicts_are_flagged(self):
        book(self.db, self.u(PATIENT_A), DR_CHEN, 1, f"{self.day}T09:00")
        block_time(self.db, self.u(DR_CHEN), f"{self.day}T08:00", f"{self.day}T12:00")  # blocked after booking
        self.assertTrue(schedule(self.db, self.u(RECEPTION_PILOT), self.day)[0]["conflict"])

    def test_patients_cannot_see_the_schedule(self):
        with self.assertRaises(Forbidden):
            schedule(self.db, self.u(PATIENT_A), self.day)

    def test_tc3_online_and_receptionist_book_the_same_slot(self):
        slot, start, results = f"{self.day}T11:00", threading.Barrier(2), []

        def attempt(who, patient_id):
            start.wait()
            try:
                results.append(book(self.db, self.u(who), DR_HADDAD, 1, slot, patient_id))
            except Rejected:
                results.append(None)

        threads = [threading.Thread(target=attempt, args=(PATIENT_A, None)),
                   threading.Thread(target=attempt, args=(RECEPTION_PILOT, PATIENT_B))]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sum(r is not None for r in results), 1)
        with tx(self.db) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM appointments WHERE slot = ? AND status = 'booked'",
                                         (slot,)).fetchone()[0], 1)
