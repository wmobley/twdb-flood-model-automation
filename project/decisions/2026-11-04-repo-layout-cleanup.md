# 2026-11-04: Bring the repository back to the scaffold layout

**Choice.** Restore the boundaries approved in the 2026-10-08 scaffold spec after a month of growth had added a second code package, four output folders, and loose files at the root.

**What moved.**

| Before | After | Why |
|---|---|---|
| `rubric_review/{winrm,remote,local,scripts}.py`, `rubric_review/powershell/`, `Fleet` and `DYNAMO_HOSTS` in `rubric_review/fleet.py` | `load_balancer/` | The spec names `load_balancer/` as the package that coordinates model runs. The VM sessions and the pool are that coordination; `rubric_review/` keeps only the checklist domain and `run_review_fleet`, which shares review work over a pool it is given. |
| `output/` (RDP quick-start PDF, video, script) | `project/deliverables/task-1/dynamo-rdp-quick-start/` with `metadata.yaml` | It is the Task 1 onboarding deliverable. Raw footage sits in an ignored `source/` folder. |
| `notebooks/outputs/2026-11-03-8-vms/` | `project/deliverables/task-3/2026-11-03-8-vm-rubric-review/` with `metadata.yaml` | Accepted run results are deliverables, not notebook state. |
| `outputs/` | `run-outputs/` (ignored) | One scratch area for runs, the name `.gitignore` and `.env.example` already used. |
| `outputs/staff-meeting-2026-11-03/*.py` | `deconstructed-notebooks/flood-depth-maps/` | The depth-map scripts are reusable processing steps, which is what that folder is for. The two private PNGs stay in `run-outputs/`. |
| `docs/rubrics/*.xlsx` | `configs/rubrics/` | Review inputs the notebook and tests read, not documentation. |
| `docs/rubrics/chatgptAPI.txt` | `project/archive/2026-10-27-manual-vm-walkthrough-transcript.txt` | A superseded working transcript. |
| `tmp/`, `StartupProfileData-NonInteractive` | deleted and ignored | Scratch images and a PowerShell cache file committed by accident. |

**Alternatives considered.** Keeping `rubric_review/` whole and renaming it was rejected because the architecture document of the same date builds the load-balancer service from the fleet logic, and the package name should say so. Git LFS for the 1.4 MB video was not adopted; it is small enough to commit.

**Approver.** Will Mobley, in session, 2026-11-04.

**Impact.** Imports changed from `rubric_review.winrm` to `load_balancer.winrm` (and the same for `remote`, `local`, `scripts`, `Fleet`, `DYNAMO_HOSTS`). The notebook, tests, and docs were updated in the same change. `pytest` covers both packages; session and pool tests now live in `tests/test_load_balancer_sessions.py`.
