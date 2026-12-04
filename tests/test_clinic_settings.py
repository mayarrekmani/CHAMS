"""Part 5: one cancellation rule, configured per clinic (CR-07, CR-08)."""
from datetime import datetime, timedelta

from chams.booking import book
from chams.cancellation import cancel, clinic_rule
from tests.helpers import DR_CHEN, PATIENT_A, DbTest


class ClinicSettingsTest(DbTest):
    def test_every_clinic_setting_is_within_the_approved_range(self):
        for clinic_id in range(1, 6):
            rule = clinic_rule(clinic_id)
            self.assertTrue(12 <= rule["cutoff_hours"] <= 72)

    def test_cr07_pilot_clinic_late_cancellation_is_allowed_with_a_warning(self):
        slot = f"{self.day}T09:00"
        appt = book(self.db, self.u(PATIENT_A), DR_CHEN, 1, slot)
        result = cancel(self.db, self.u(PATIENT_A), appt, now=datetime.fromisoformat(slot) - timedelta(hours=10))
        self.assertEqual(result["status"], "cancelled")
        self.assertIn("24 hours", result["warning"])

    def test_cr08_clinic3_cancellation_inside_48_hours_is_a_no_show(self):
        slot = f"{self.day}T14:00"  # Dr. Chen's afternoon at Clinic 3
        appt = book(self.db, self.u(PATIENT_A), DR_CHEN, 3, slot)
        result = cancel(self.db, self.u(PATIENT_A), appt, now=datetime.fromisoformat(slot) - timedelta(hours=30))
        self.assertEqual(result["status"], "no_show")

    def test_cr08_clinic3_cancellation_before_48_hours_is_normal(self):
        slot = f"{self.day}T14:30"
        appt = book(self.db, self.u(PATIENT_A), DR_CHEN, 3, slot)
        result = cancel(self.db, self.u(PATIENT_A), appt, now=datetime.fromisoformat(slot) - timedelta(hours=50))
        self.assertEqual(result, {"status": "cancelled", "warning": None})
