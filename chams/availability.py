"""US1 (FR3): professionals set their hours per clinic and block time off."""
from datetime import datetime

from .db import Forbidden, Rejected, audit, tx


def _hhmm(value):
    datetime.strptime(value, "%H:%M")  # raises ValueError on bad input
    return value


def set_hours(db, user, clinic_id, weekday, start, end):
    if user["role"] != "professional":
        raise Forbidden("only professionals set their own hours")
    start, end = _hhmm(start), _hhmm(end)
    if not 0 <= int(weekday) <= 6 or start >= end:
        raise Rejected("weekday must be 0-6 and start must be before end")
    with tx(db) as con:
        clash = con.execute(
            """SELECT c.name FROM hours h JOIN clinics c ON c.id = h.clinic_id
               WHERE h.professional_id = ? AND h.weekday = ? AND h.start_time < ? AND ? < h.end_time""",
            (user["id"], weekday, end, start)).fetchone()
        if clash:
            raise Rejected(f"these hours overlap your hours at {clash['name']}")
        cur = con.execute(
            "INSERT INTO hours (professional_id, clinic_id, weekday, start_time, end_time) VALUES (?, ?, ?, ?, ?)",
            (user["id"], clinic_id, weekday, start, end))
        audit(con, user["id"], "set_hours")
        return cur.lastrowid


def block_time(db, user, start_at, end_at):
    if user["role"] != "professional":
        raise Forbidden("only professionals block their own time")
    if datetime.fromisoformat(start_at) >= datetime.fromisoformat(end_at):
        raise Rejected("start must be before end")
    with tx(db) as con:
        cur = con.execute("INSERT INTO time_off (professional_id, start_at, end_at) VALUES (?, ?, ?)",
                          (user["id"], start_at, end_at))
        audit(con, user["id"], "block_time")
        return cur.lastrowid


def my_hours(db, user):
    with tx(db) as con:
        return [dict(r) for r in con.execute(
            """SELECT h.weekday, h.start_time, h.end_time, c.name AS clinic FROM hours h
               JOIN clinics c ON c.id = h.clinic_id WHERE h.professional_id = ? ORDER BY h.weekday, h.start_time""",
            (user["id"],))]
