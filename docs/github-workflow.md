# GitHub workflow (report Part 6): where each piece lives

| Report says | In this repository |
|---|---|
| `main` protected, always releasable, no direct pushes | Branch protection on `main`: pull request required, CI checks required, no force pushes |
| Branch types `feature/`, `fix/`, `config/`, `hotfix/` | See the closed pull requests, e.g. `feature/US2-slot-search`, `config/CR-08-clinic3-cutoff` |
| Small commits that reference the story | Commit titles start with the story or CR, e.g. `US2: reject booking when slot is already taken` |
| Pull request from a template | `.github/PULL_REQUEST_TEMPLATE.md` (what changed, story or CR, how tested, patient data?) |
| CI on every pull request; a failed check blocks the merge | `.github/workflows/ci.yml`: build and unit tests, NFR1 concurrency test, security scan |
| Secret scanning | GitHub secret scanning and push protection are turned on for the repository |
| CODEOWNERS for booking, access control and clinic settings | `.github/CODEOWNERS` |
| Squash merge | Only squash merging is enabled in the repository settings |
| Each clinic's settings edit is its own pull request linked to a CR | `config/clinics.json` changed only in `config/CR-08-clinic3-cutoff` |
| Releases are tags | `v1.0` pilot clinic (US1–US4), `v1.1` CR-07 and CR-08; `v1.2` milestone for all five clinics |
| Backlog, sprints, story points | The CHAMS Delivery Board (GitHub Project), with the Status, Sprint and Story points fields |
| Change requests tracked and linked to FR and stories | Issues labelled `change-request` and `docs/change-requests.md` |

## Path of a change

1. Branch from the latest `main` and name the branch after the story or CR.
2. Make small commits that reference the story.
3. Bring in `main` every day so conflicts stay small.
4. Open a pull request using the template and link the issue with `Closes #n`.
5. Wait for CI to pass and get a review from a code owner.
6. Squash-merge. The issue closes and the card moves to **Done** on the board.

## Team setup note

The repository is owned by one account. Before Sprint 1, add the other team members as collaborators. Then turn on "Require review from Code Owners" with one approval (two for booking code), as the report describes.
