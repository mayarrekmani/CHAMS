"""US2 acceptance criteria and TC1 (sequential attempts)."""
from chams.availability import block_time
from chams.booking import book, free_slots, my_appointments
from chams.db import Forbidden, Rejected, tx
from tests.helpers import DR_CHEN, PATIENT_A, PATIENT_B, DbTest


class BookingTest(DbTest):
    def test_search_shows_only_slots_inside_hours(self):
        slots = free_slots(self.db, self.day, clinic_id=1, professional_id=DR_CHEN)
        self.assertEqual(slots[0]["slot"], f"{self.day}T09:00")
        self.assertEqual(slots[-1]["slot"], f"{self.day}T11:30")  # pilot hours end at 12:00

    def test_search_filters_by_service(self):
        slots = free_slots(self.db, self.day, service="Physiotherapy")
        self.assertTrue(slots and all(s["service"] == "Physiotherapy" for s in slots))

    def test_booking_is_confirmed_immediately_and_leaves_search(self):
        slot = f"{self.day}T09:00"
        appt_id = book(self.db, self.u(PATIENT_A), DR_CHEN, 1, slot)
        self.assertTrue(appt_id)
        self.assertNotIn(slot, [s["slot"] for s in free_slots(self.db, self.day, professional_id=DR_CHEN)])
        self.assertEqual(my_appointments(self.db, self.u(PATIENT_A))[0]["slot"], slot)

    def test_tc1_sequential_attempts(self):
        slot = f"{self.day}T09:30"
        book(self.db, self.u(PATIENT_A), DR_CHEN, 1, slot)
        with self.assertRaises(Rejected):
            book(self.db, self.u(PATIENT_B), DR_CHEN, 1, slot)
        with tx(self.db) as con:
            n = con.execute("SELECT COUNT(*) FROM appointments WHERE slot = ? AND status = 'booked'", (slot,)).fetchone()[0]
        self.assertEqual(n, 1)

    def test_slot_outside_hours_is_rejected(self):
        with self.assertRaises(Rejected):
            book(self.db, self.u(PATIENT_A), DR_CHEN, 1, f"{self.day}T20:00")

    def test_professionals_cannot_book(self):
        with self.assertRaises(Forbidden):
            book(self.db, self.u(DR_CHEN), DR_CHEN, 1, f"{self.day}T09:00")

    def test_blocked_time_leaves_search_at_once(self):
        before = [s["slot"] for s in free_slots(self.db, self.day, professional_id=DR_CHEN)]
        self.assertIn(f"{self.day}T09:00", before)
        block_time(self.db, self.u(DR_CHEN), f"{self.day}T09:00", f"{self.day}T10:00")
        after = [s["slot"] for s in free_slots(self.db, self.day, professional_id=DR_CHEN)]
        self.assertNotIn(f"{self.day}T09:00", after)
        self.assertNotIn(f"{self.day}T09:30", after)
        self.assertIn(f"{self.day}T10:00", after)
