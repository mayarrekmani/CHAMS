"""US2 (FR1): search free slots and book them. NFR1: a slot is never confirmed twice."""
import sqlite3
from datetime import date as Date, datetime, timedelta

from .db import Forbidden, Rejected, audit, tx

SLOT_MINUTES = 30


def free_slots(db, date, clinic_id=None, professional_id=None, service=None):
    day = Date.fromisoformat(date)
    with tx(db) as con:
        hours = con.execute(
            """SELECT h.*, u.name AS professional, u.service, c.name AS clinic FROM hours h
               JOIN users u ON u.id = h.professional_id JOIN clinics c ON c.id = h.clinic_id
               WHERE h.weekday = ? AND (? IS NULL OR h.clinic_id = ?) AND (? IS NULL OR h.professional_id = ?)
                 AND (? IS NULL OR u.service = ?)""",
            (day.weekday(), clinic_id, clinic_id, professional_id, professional_id, service, service)).fetchall()
        taken = {(r[0], r[1]) for r in con.execute(
            "SELECT professional_id, slot FROM appointments WHERE status = 'booked' AND slot LIKE ?", (f"{date}%",))}
        off = con.execute("SELECT professional_id, start_at, end_at FROM time_off").fetchall()
    slots = []
    for h in hours:
        t = datetime.fromisoformat(f"{date}T{h['start_time']}")
        end = datetime.fromisoformat(f"{date}T{h['end_time']}")
        while t + timedelta(minutes=SLOT_MINUTES) <= end:
            slot = t.isoformat(timespec="minutes")
            blocked = any(o[0] == h["professional_id"] and o[1] <= slot < o[2] for o in off)
            if not blocked and (h["professional_id"], slot) not in taken:
                slots.append({"professional_id": h["professional_id"], "professional": h["professional"],
                              "service": h["service"], "clinic_id": h["clinic_id"], "clinic": h["clinic"], "slot": slot})
            t += timedelta(minutes=SLOT_MINUTES)
    return sorted(slots, key=lambda s: (s["slot"], s["professional"]))


def book(db, user, professional_id, clinic_id, slot, patient_id=None):
    """Patients book for themselves; receptionists book for callers at their own clinic (FR4)."""
    if user["role"] == "patient":
        patient_id = user["id"]
    elif user["role"] == "receptionist":
        if int(clinic_id) != user["clinic_id"]:
            raise Forbidden("receptionists book only at their own clinic")
        if patient_id is None:
            raise Rejected("choose the patient to book for")
    else:
        raise Forbidden("professionals do not book appointments")
    # Fast application-level check: gives the patient a clear answer for the common case.
    if not any(s["professional_id"] == int(professional_id) and s["clinic_id"] == int(clinic_id)
               for s in free_slots(db, slot[:10], clinic_id, professional_id) if s["slot"] == slot):
        raise Rejected("this slot is not available")
    try:
        with tx(db) as con:
            cur = con.execute(
                "INSERT INTO appointments (patient_id, professional_id, clinic_id, slot, booked_by) VALUES (?, ?, ?, ?, ?)",
                (patient_id, professional_id, clinic_id, slot, user["id"]))
            audit(con, user["id"], "book", cur.lastrowid)
            return cur.lastrowid
    except sqlite3.IntegrityError:
        # Two requests passed the check above at the same moment; the unique index let only one in.
        raise Rejected("this slot was just taken, please choose another time") from None


def my_appointments(db, user):
    if user["role"] != "patient":
        raise Forbidden("only patients list their own appointments")
    with tx(db) as con:
        rows = con.execute(
            """SELECT a.id, a.slot, a.status, u.name AS professional, c.name AS clinic, a.clinic_id, a.professional_id
               FROM appointments a JOIN users u ON u.id = a.professional_id JOIN clinics c ON c.id = a.clinic_id
               WHERE a.patient_id = ? ORDER BY a.slot""", (user["id"],)).fetchall()
        audit(con, user["id"], "view_own_appointments")
    return [dict(r) for r in rows]
