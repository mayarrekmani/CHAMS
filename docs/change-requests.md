# Change request log

Baselined requirements change only through this log and the Change Control Board (CCB), which is chaired by the Product Owner (report Part 5).

Statuses: Logged → Under analysis → Approved / Rejected → In sprint → Done

| ID | From | Request | Affects | Decision | Baseline | Status |
|---|---|---|---|---|---|---|
| CR-07 | Pilot clinic | 24-hour cancellation cutoff | FR2, US3, US4 | Approved as a clinic setting | v1.0 → v1.1 | Done (`config/CR-08-clinic3-cutoff`, tag v1.1) |
| CR-08 | Clinic 3 | 48-hour cutoff; a late cancellation is recorded as a no-show | FR2, NFR2, US3, US4 | Approved as a clinic setting; the privacy officer approved recording no-shows | v1.0 → v1.1 | Done (`config/CR-08-clinic3-cutoff`, tag v1.1) |

## Decision taken by the CCB on CR-07 and CR-08

There is one cancellation rule, and each clinic sets its own values in `config/clinics.json`:

| Clinic | Cutoff | Late cancellation |
|---|---|---|
| Pilot clinic (CR-07) | 24 h | Allowed with a warning |
| Clinic 3 (CR-08) | 48 h | Recorded as a no-show |
| Other clinics | 24 h (default) | Allowed with a warning |

The cutoff must be between 12 and 72 hours. The code refuses any other value.

These rules apply at every clinic and no setting can change them:
- A cancelled slot returns to search at once (FR2).
- A slot is never confirmed twice (NFR1).
- Patients see only their own appointments (NFR2).

**Rejected alternative:** a separate code version for each clinic. That would mean five versions to test and every fix applied five times.
