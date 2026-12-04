# CHAMS: Community Healthcare Appointment Management System

COMP 354 team project. Team: Mayar Rekmani, Karam Midani, Nicolas Sorescu, Roman Stikhin.

This repository holds three things:

1. **The report and presentation:** [`docs/report/CHAMS_Report.pdf`](docs/report/CHAMS_Report.pdf) and [`docs/report/CHAMS_Full_Presentation.pptx`](docs/report/CHAMS_Full_Presentation.pptx).
2. **The project board:** [CHAMS Delivery Board](https://github.com/users/mayarrekmani/projects/2), showing the backlog, sprints, story points and change requests.
3. **A working demo** of the MVP from report Part 2. It follows the GitHub workflow from Part 6 and the tests from Part 7.

## Run the demo

You need Python 3.10 or newer. There are no packages to install.

```bash
python -m chams.server        # then open http://localhost:8000
python -m unittest -v         # run all tests (29)
```

Use **Signed in as** at the top of the page to switch between demo users. All demo data is synthetic, so no real patient data is used (R3).

| Demo user | Role | What to try |
|---|---|---|
| Alice Martin, Ben Tremblay | Patient | Search, book, cancel and reschedule (FR1, FR2) |
| Dr. Lena Chen, Dr. Omar Haddad | Professional | Add hours per clinic, try an overlapping time, block time off (FR3) |
| Rita (Pilot clinic), Sam (Clinic 3) | Receptionist | Clinic schedule, book for a caller, conflict flags (FR4) |

**Double-booking check:** the button at the bottom of the page sends 20 booking requests for one slot at the same moment. Exactly one is confirmed (NFR1).

**Per-clinic cancellation rule:** Dr. Chen works mornings at the Pilot clinic and afternoons at Clinic 3. Cancelling a Clinic 3 appointment less than 48 hours ahead records a no-show (CR-08). At the Pilot clinic, a cancellation less than 24 hours ahead only shows a warning (CR-07).

## Traceability: report → code → tests

| Report item | Code | Tests |
|---|---|---|
| US1 / FR3: hours per clinic, time off | `chams/availability.py` | `tests/test_availability.py` |
| US2 / FR1: search and book | `chams/booking.py` | `tests/test_booking.py` (includes TC1) |
| NFR1: never two bookings for one slot | unique index `one_booking_per_slot` in `chams/db.py`, plus the check in `booking.book` | `tests/test_concurrency.py` (TC2: 100 simultaneous requests) |
| US3 / FR2: cancel, reschedule | `chams/cancellation.py` | `tests/test_cancellation.py` |
| Part 5: CR-07, CR-08, one rule configured per clinic | `config/clinics.json` (cutoff 12–72 h) | `tests/test_clinic_settings.py` |
| US4 / FR4: receptionist schedule | `chams/reception.py` | `tests/test_reception.py` (includes TC3) |
| NFR2: role-based access, audit log | role checks in each module, `audit_log` table | `Forbidden` cases in every test file |

**Part 7 fix in code.** The application check gives a clear "not available" message in the common case. When two requests pass that check at the same moment, the database's unique index on (professional, slot) accepts only one, and the other gets "this slot was just taken".

## How we use GitHub (report Part 6)

See [`docs/github-workflow.md`](docs/github-workflow.md) for the full mapping. In short:

- `main` is protected. Every change arrives through a pull request, and the CI checks must pass before it merges.
- Branches are named `feature/US2-...`, `fix/...`, `config/CR-08-...` and `hotfix/...`. Pull requests are squash-merged.
- CI runs on every pull request: build, unit tests, the NFR1 concurrency test, and a security scan. GitHub secret scanning is also on.
- `CODEOWNERS` covers booking logic, access control and clinic settings.
- Releases are tags: `v1.0` (pilot clinic) and `v1.1` (CR-07 and CR-08). `v1.2` (all five clinics) is the open milestone on the board.
- Change requests are tracked in [`docs/change-requests.md`](docs/change-requests.md) and as issues labelled `change-request`.

## What the demo leaves out

The demo shows the four MVP functions and the rules behind them. It is not a production system:

- Demo users are picked from a menu. There is no real login.
- It uses SQLite, not a hosted database.
- It has no encryption, deployment or monitoring. Report Part 8 covers these, but they are outside a local demo.
