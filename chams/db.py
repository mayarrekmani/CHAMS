"""Database schema, connection helper and demo data for CHAMS."""
import sqlite3
from contextlib import contextmanager


class Rejected(Exception):
    """A request that breaks a business rule (slot taken, overlap, bad input)."""


class Forbidden(Exception):
    """A user asking for data or an action their role does not allow (NFR2)."""


SCHEMA = """
PRAGMA journal_mode = WAL;
CREATE TABLE IF NOT EXISTS clinics (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('patient', 'professional', 'receptionist')),
    clinic_id INTEGER REFERENCES clinics(id),
    service TEXT
);
CREATE TABLE IF NOT EXISTS hours (
    id INTEGER PRIMARY KEY,
    professional_id INTEGER NOT NULL REFERENCES users(id),
    clinic_id INTEGER NOT NULL REFERENCES clinics(id),
    weekday INTEGER NOT NULL CHECK (weekday BETWEEN 0 AND 6),
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS time_off (
    id INTEGER PRIMARY KEY,
    professional_id INTEGER NOT NULL REFERENCES users(id),
    start_at TEXT NOT NULL,
    end_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY,
    patient_id INTEGER NOT NULL REFERENCES users(id),
    professional_id INTEGER NOT NULL REFERENCES users(id),
    clinic_id INTEGER NOT NULL REFERENCES clinics(id),
    slot TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'booked' CHECK (status IN ('booked', 'cancelled', 'no_show')),
    booked_by INTEGER NOT NULL REFERENCES users(id)
);
-- NFR1: the database itself refuses a second active booking for one professional and slot.
CREATE UNIQUE INDEX IF NOT EXISTS one_booking_per_slot
    ON appointments (professional_id, slot) WHERE status = 'booked';
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY,
    at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    user_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    appointment_id INTEGER
);
"""


@contextmanager
def tx(db):
    """One connection per call, committed on success, so threads never share a connection."""
    con = sqlite3.connect(db, timeout=30)
    con.row_factory = sqlite3.Row
    try:
        with con:
            yield con
    finally:
        con.close()


def init(db):
    con = sqlite3.connect(db, timeout=30)
    con.executescript(SCHEMA)
    con.close()


def user(db, user_id):
    with tx(db) as con:
        row = con.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        raise Forbidden("unknown user")
    return dict(row)


def audit(con, user_id, action, appointment_id=None):
    con.execute("INSERT INTO audit_log (user_id, action, appointment_id) VALUES (?, ?, ?)",
                (user_id, action, appointment_id))


def seed(db):
    """Synthetic demo data only: no real patient data (R3)."""
    init(db)
    with tx(db) as con:
        if con.execute("SELECT COUNT(*) FROM clinics").fetchone()[0]:
            return
        con.executemany("INSERT INTO clinics (id, name) VALUES (?, ?)",
                        [(1, "Pilot clinic"), (2, "Clinic 2"), (3, "Clinic 3"), (4, "Clinic 4"), (5, "Clinic 5")])
        con.executemany("INSERT INTO users (id, name, role, clinic_id, service) VALUES (?, ?, ?, ?, ?)", [
            (1, "Alice Martin", "patient", None, None),
            (2, "Ben Tremblay", "patient", None, None),
            (3, "Dr. Lena Chen", "professional", None, "Family medicine"),
            (4, "Dr. Omar Haddad", "professional", None, "Physiotherapy"),
            (5, "Rita (reception)", "receptionist", 1, None),
            (6, "Sam (reception)", "receptionist", 3, None),
        ])
        # Dr. Chen works at two clinics on the same weekdays: mornings at the pilot, afternoons at Clinic 3.
        rows = []
        for wd in range(5):
            rows += [(3, 1, wd, "09:00", "12:00"), (3, 3, wd, "13:00", "17:00"), (4, 1, wd, "09:00", "16:00")]
        con.executemany(
            "INSERT INTO hours (professional_id, clinic_id, weekday, start_time, end_time) VALUES (?, ?, ?, ?, ?)", rows)
