"""US3 (FR2 v1.1): cancel or reschedule, with a cancellation cutoff configured per clinic."""
import json
from datetime import datetime
from pathlib import Path

from .booking import book
from .db import Forbidden, Rejected, audit, tx

SETTINGS_FILE = Path(__file__).resolve().parent.parent / "config" / "clinics.json"


def clinic_rule(clinic_id):
    settings = json.loads(SETTINGS_FILE.read_text())
    rule = settings["clinics"].get(str(clinic_id), settings["default"])
    # FR2 v1.1: the cutoff may only be set between 12 and 72 hours.
    if not 12 <= rule["cutoff_hours"] <= 72 or rule["late_cancellation"] not in ("warn", "no_show"):
        raise ValueError(f"invalid cancellation setting for clinic {clinic_id}")
    return rule


def _own_appointment(con, user, appointment_id):
    appt = con.execute("SELECT * FROM appointments WHERE id = ?", (appointment_id,)).fetchone()
    if appt is None or appt["status"] != "booked":
        raise Rejected("no active appointment with this id")
    allowed = (user["role"] == "patient" and appt["patient_id"] == user["id"]) or \
              (user["role"] == "receptionist" and appt["clinic_id"] == user["clinic_id"])
    if not allowed:
        raise Forbidden("you can only change your own appointments")  # NFR2
    return appt


def cancel(db, user, appointment_id, now=None):
    now = now or datetime.now()
    with tx(db) as con:
        appt = _own_appointment(con, user, appointment_id)
        rule = clinic_rule(appt["clinic_id"])
        hours_left = (datetime.fromisoformat(appt["slot"]) - now).total_seconds() / 3600
        late = hours_left < rule["cutoff_hours"]
        status = "no_show" if late and rule["late_cancellation"] == "no_show" else "cancelled"
        # Either way the slot leaves 'booked', so it is free in search at once (FR2).
        con.execute("UPDATE appointments SET status = ? WHERE id = ?", (status, appointment_id))
        audit(con, user["id"], "cancel", appointment_id)
    warning = None
    if late:
        warning = (f"Cancelled less than {rule['cutoff_hours']} hours before: "
                   + ("recorded as a no-show." if status == "no_show" else "late cancellation noted."))
    return {"status": status, "warning": warning}


def reschedule(db, user, appointment_id, new_slot, now=None):
    """The old slot is kept until the new one is confirmed."""
    with tx(db) as con:
        appt = dict(_own_appointment(con, user, appointment_id))
    new_id = book(db, user, appt["professional_id"], appt["clinic_id"], new_slot, appt["patient_id"])
    result = cancel(db, user, appointment_id, now)
    return {"new_appointment_id": new_id, **result}
