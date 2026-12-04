"""US4 (FR4): the receptionist's daily and weekly schedule for their own clinic."""
from datetime import date as Date, timedelta

from .db import Forbidden, audit, tx


def schedule(db, user, start_date, days=7):
    if user["role"] != "receptionist":
        raise Forbidden("only receptionists see the clinic schedule")
    start = Date.fromisoformat(start_date)
    end = (start + timedelta(days=days)).isoformat()
    with tx(db) as con:
        rows = con.execute(
            """SELECT a.id, a.slot, p.name AS patient, u.name AS professional, a.professional_id,
                      EXISTS (SELECT 1 FROM time_off t WHERE t.professional_id = a.professional_id
                              AND t.start_at <= a.slot AND a.slot < t.end_at) AS conflict
               FROM appointments a JOIN users p ON p.id = a.patient_id JOIN users u ON u.id = a.professional_id
               WHERE a.clinic_id = ? AND a.status = 'booked' AND a.slot >= ? AND a.slot < ?
               ORDER BY a.slot""", (user["clinic_id"], start.isoformat(), end)).fetchall()
        audit(con, user["id"], "view_schedule")
    # A conflict is a booking that now falls inside time the professional blocked off.
    return [dict(r, conflict=bool(r["conflict"])) for r in rows]


def patients(db, user):
    if user["role"] != "receptionist":
        raise Forbidden("only receptionists look up patients")
    with tx(db) as con:
        return [dict(r) for r in con.execute("SELECT id, name FROM users WHERE role = 'patient' ORDER BY name")]
