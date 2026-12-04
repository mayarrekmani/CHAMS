"""US3 acceptance criteria."""
from datetime import datetime, timedelta

from chams.booking import book, free_slots
from chams.cancellation import cancel, reschedule
from chams.db import Forbidden, Rejected, tx
from tests.helpers import DR_CHEN, PATIENT_A, PATIENT_B, DbTest


class CancellationTest(DbTest):
    def setUp(self):
        super().setUp()
        self.slot = f"{self.day}T09:00"
        self.appt = book(self.db, self.u(PATIENT_A), DR_CHEN, 1, self.slot)
        self.early = datetime.fromisoformat(self.slot) - timedelta(days=3)

    def test_cancelled_slot_returns_to_search_at_once(self):
        result = cancel(self.db, self.u(PATIENT_A), self.appt, now=self.early)
        self.assertEqual(result, {"status": "cancelled", "warning": None})
        self.assertIn(self.slot, [s["slot"] for s in free_slots(self.db, self.day, professional_id=DR_CHEN)])

    def test_patients_change_only_their_own_appointments(self):
        with self.assertRaises(Forbidden):
            cancel(self.db, self.u(PATIENT_B), self.appt, now=self.early)

    def test_reschedule_keeps_old_slot_until_new_one_is_confirmed(self):
        taken = f"{self.day}T09:30"
        book(self.db, self.u(PATIENT_B), DR_CHEN, 1, taken)
        with self.assertRaises(Rejected):
            reschedule(self.db, self.u(PATIENT_A), self.appt, taken, now=self.early)
        with tx(self.db) as con:  # the failed reschedule left the original booking in place
            self.assertEqual(con.execute("SELECT status FROM appointments WHERE id = ?", (self.appt,)).fetchone()[0], "booked")
        result = reschedule(self.db, self.u(PATIENT_A), self.appt, f"{self.day}T10:00", now=self.early)
        self.assertEqual(result["status"], "cancelled")

    def test_cancelled_appointment_cannot_be_cancelled_twice(self):
        cancel(self.db, self.u(PATIENT_A), self.appt, now=self.early)
        with self.assertRaises(Rejected):
            cancel(self.db, self.u(PATIENT_A), self.appt, now=self.early)
