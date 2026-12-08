# Notebooks

| What | For |
|---|---|
| [rubric-fppg-deliverables-review.ipynb](rubric-fppg-deliverables-review.ipynb) | The model review. It takes a submission zip, finds every HEC-RAS plan and HEC-HMS run, applies the *C – Modeling Review* tests of the FPPG Project Deliverables Checklist, and writes an HTML report and a filled checklist workbook. |
| [flood-depth-maps/](flood-depth-maps/) | Scripts that draw maximum-depth maps from HEC-RAS 1D and 2D results. |

**Reading the notebook.** GitHub shows it as a read-only page: the explanations, the code, and the output saved from
the last run. The settings a reviewer changes are all in section 1. What each test does is in
[what the review checks](../docs/what-the-review-checks.md).

**Running the notebook.** It is installed on every DYNAMO VM. Sign in with Remote Desktop and double-click the
**TWDB Rubric Review** shortcut; the [user guide](../docs/user-guide.md) has the steps. You don't need to download
anything from GitHub.

## Technical notes

The notebook has three modes. `MODE="local"` runs on the VM you are signed in to (the default on Windows).
`MODE="winrm"` runs from your own machine over PowerShell remoting, with the VM hostnames in `DYNAMO_HOSTS` in
`.env`. `MODE="ssh"` is not currently usable.

In `winrm` mode `HOSTS` can list several VMs (the default is every VM in `DYNAMO_HOSTS`). The submission is then
staged on every VM; a VM whose upload fails is reported and dropped from the run. Each VM takes the next untested plan
or run as soon as it is free, and the report names the VM that tested each one. Logins are made one VM at a time, one
attempt each, and stop at the first failure to avoid locking the shared account.

The checklist logic lives in `src/rubric_review/`, VM sessions and the pool in `src/load_balancer/`
(`src/load_balancer/fleet.py` connects and stages, `src/rubric_review/fleet.py` shares out the work). The checklist
template is `configs/rubrics/FPPG_Project_Deliverables Checklist_FINAL.xlsx`; its example model names are ignored.
Outputs go to `run-outputs/rubric-review/` (git-ignored). Install with `pip install -e ".[rubric]"`.

The project-area footprint check also needs `geopandas`, `h5py` and `matplotlib` (the `rubric-geo` extra; `conda
install geopandas h5py matplotlib` is more reliable on Windows). The HDF paths it reads for the footprint
(`Geometry/2D Flow Areas/*/Perimeter`, `Cross Sections`, `River Centerlines`) follow HEC-RAS 6.x geometry files.

HEC-RAS computes have run on the VMs in the reviews of 2026-11-03 and 2026-12-01. The submissions reviewed so far
were HEC-RAS only, so the HEC-HMS compute command has not yet been exercised by a review.
