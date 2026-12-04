"""US1 acceptance criteria."""
from chams.availability import set_hours
from chams.db import Forbidden, Rejected
from tests.helpers import DR_CHEN, DR_HADDAD, PATIENT_A, DbTest


class AvailabilityTest(DbTest):
    def test_hours_can_be_set_per_clinic_and_weekday(self):
        set_hours(self.db, self.u(DR_HADDAD), 2, 5, "09:00", "11:00")  # Saturday at Clinic 2
        self.assertTrue(set_hours(self.db, self.u(DR_HADDAD), 4, 6, "09:00", "11:00"))

    def test_overlapping_hours_at_two_clinics_are_rejected(self):
        # Dr. Chen already works 13:00-17:00 at Clinic 3 on Mondays.
        with self.assertRaisesRegex(Rejected, "Clinic 3"):
            set_hours(self.db, self.u(DR_CHEN), 2, 0, "16:00", "18:00")

    def test_only_professionals_set_hours(self):
        with self.assertRaises(Forbidden):
            set_hours(self.db, self.u(PATIENT_A), 1, 0, "09:00", "10:00")
