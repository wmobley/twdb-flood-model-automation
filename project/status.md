# Project status

Updated 2026-12-08. TWDB contract No. 2601793064, term 2026-10-01 to 2028-01-31. The [contract](contract/)'s
Exhibit A (Statement of Work) defines the three tasks below.

## At a glance

| Contract task | Where it stands |
|---|---|
| Task 1: onboarding and computing infrastructure | Reviewers can sign in to the DYNAMO VMs and run the review from a desktop shortcut. The Remote Desktop quick start is a draft. |
| Task 2: model execution resources | A review's plans are shared across the eight DYNAMO VMs and run in parallel. The batch path through DYNAMO and Tapis is designed, not built. |
| Task 3: automation and workflow development | The review notebook checks every HEC-RAS plan and HEC-HMS run in a submission and writes a report and checklist workbook. Two test models have been fully reviewed. |

## Task 1: onboarding and computing infrastructure

Done:
- The review is installed for all users on the eight DYNAMO VMs, with a **TWDB Rubric Review** desktop shortcut
  (updated 2026-12-03). How to use it: [user guide](../docs/user-guide.md).
- An installer for a Windows modeling workstation (HEC-RAS, HEC-HMS, QGIS, Miniforge) with automated tests
  (`scripts/windows/Install-ModelingWorkstation.ps1`).

In progress:
- Remote Desktop quick start, [PDF](deliverables/task-1/dynamo-rdp-quick-start/dynamo-windows-rdp-quick-start.pdf) and
  [short video](deliverables/task-1/dynamo-rdp-quick-start/dynamo-windows-rdp-quick-start.mp4) (draft). Still open:
  confirming the two-factor sign-in steps with the DYNAMO administrator.

## Task 2: model execution resources

Done:
- The notebook spreads a submission's plans across the eight VMs: each VM takes the next untested plan as soon as it
  is free. It also runs on a single VM.
- Measured on real submissions:
  - SwissAlpine_2D: 14 plans in about 25 minutes on eight VMs. Each plan took 10 to 16 minutes, about 175 minutes
    run one after another.
  - Arroyo Doble: 6 plans in 24 minutes on eight VMs, against 77 minutes on one VM.

Not done yet:
- Moving models and outputs through Tapis Files (TACC storage) is written and unit-tested but has not been run
  against real storage.
- The batch path, in which DYNAMO starts a Tapis workflow that hands a model package to a load-balancer service, is
  designed ([compute architecture](../docs/developer/design/2026-11-04-hecras-compute-architecture.md)) but not
  built.

## Task 3: automation and workflow development

Done:
- The review notebook ([notebooks/](../notebooks/)) finds every HEC-RAS plan and HEC-HMS run in a submission, applies
  the modeling-review tests of the FPPG Project Deliverables Checklist, and writes an HTML report and a filled
  checklist workbook. What it checks: [what the review checks](../docs/what-the-review-checks.md).
- Two test models fully reviewed:
  - SwissAlpine_2D, 2026-11-03: [report (PDF)](deliverables/task-3/2026-11-03-8-vm-rubric-review/report.pdf) and
    workbook.
  - Arroyo Doble, 2026-12-01: 5 of 6 plans computed cleanly. One stopped at mesh generation, and the report shows the
    HEC-RAS error.
- Scripts that draw maximum-depth maps from HEC-RAS 1D and 2D results
  ([notebooks/flood-depth-maps/](../notebooks/flood-depth-maps/)), a candidate figure for the report.

In progress:
- A review of the WYC_T03 test model on eight VMs under a new VM account (2026-12-08), held up by a first-run prompt
  in HEC-RAS.

## Original milestones

| Milestone | Status |
|---|---|
| 1. Confirm representative models, software versions, storage, and worker access | Test models and VM software confirmed; storage locations on TACC not yet decided |
| 2. Take one model through staging, execution, status capture, and output collection | Done (Arroyo Doble, on one VM and on eight) |
| 3. Document one reusable processing step | Done: flood-depth map scripts |
| 4. Produce one reviewer-facing notebook and archive the resulting artifact | Notebook done; the 2026-11-03 review is a draft deliverable |
