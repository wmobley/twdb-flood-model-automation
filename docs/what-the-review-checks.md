# What the review checks

This page is for TWDB flood-model project managers and reviewers. It explains what the automated rubric review tests for each model, what each result means, and where the code behind it is, so you can trust or question a result without reading Python.

## How the review works

The rubric review opens a model submission (a zip file, or a folder already extracted on the DYNAMO Windows VMs). It finds every HEC-RAS plan and every HEC-HMS simulation run in the submission. Models are never matched by name; the example names in the checklist template are ignored. Each plan or run gets three tests from section C, "Modeling Review", of the FPPG Project Deliverables Checklist. When `RUN_MODELS` is on, each plan or run is also computed with the HEC software installed on the VM. The review writes an HTML report and a copy of the checklist workbook with one three-row block per model. To run it, see the [user guide](user-guide.md#running-the-rubric-review-on-a-dynamo-vm).

| Checklist item (as the notebook words it) | Label in the report | Section |
|---|---|---|
| Model runs with no errors | Runs without errors | [1](#1-model-runs-with-no-errors) |
| All events in the Scope of Work are represented | Scope of Work events | [2](#2-all-events-in-the-scope-of-work-are-represented) |
| Project Area in the Grant Agreement is represented | Project area | [3](#3-project-area-in-the-grant-agreement-is-represented) |

## What each result means

| Result | Workbook "Included" column | Report badge | Meaning |
|---|---|---|---|
| Y | Y | Pass | The automated test passed. |
| N | N | Fail | The test failed. The comment says why. |
| blank | blank | Reviewer | The tool could not decide. The comment gives the evidence for a person to judge. |

A model's overall result is Pass when all three tests pass, Fail when any test fails, and Reviewer when no test fails but at least one is blank ([source](../src/rubric_review/review.py#L74-L77)).

## 1. Model runs with no errors

Checklist item: "Model runs with no errors".

Terms: a *plan* is one HEC-RAS scenario, and a *run* is one HEC-HMS simulation. *Computing* means running the model. The *plan HDF* is the results file HEC-RAS writes for a plan (for example `Model.p01.hdf`). The *compute messages* are the log HEC-RAS writes while it computes (`computeMsgs.txt`). A *DSS* file (`.dss`) is the HEC-DSS results file HEC-HMS writes.

**Before any compute.** A HEC-RAS plan needs its geometry file and flow file in the project folder. A HEC-HMS run needs a basin model and a control specification (the run's timing settings). Either missing gives N.

**When computing.** With `RUN_MODELS = True`, the tool starts the plan or run on the VM and checks it until it ends. There is no time limit. Afterwards it reads:

- the process exit code;
- HEC-RAS: the compute messages written during the run, any `.data_errors.txt` file written during the run, and whether the plan HDF was written. HEC-RAS can exit with code 0 and record geometry or mesh failures only in a `<project>.pNN.data_errors.txt` file. Every non-blank line in such a file counts as an error;
- HEC-HMS: the run's output log written during the run, and whether at least one new `.dss` file was written.

| Result | When it happens |
|---|---|
| N | A HEC-RAS geometry or flow file is missing, or a HEC-HMS run has no basin or no control. Or, after computing: a message line contains the whole word `error`, `errors`, `exception`, `failed`, `traceback` or `abort...`; a data_errors file has any line; the exit code is not 0; the HEC-RAS plan HDF was not written; or no new `.dss` file was written. |
| Y | Computed with no error lines, exit code 0, and results written (the plan HDF for HEC-RAS, at least one new `.dss` file for HEC-HMS). |
| blank | `RUN_MODELS` is False and the inputs are present, so nothing was computed. Or no usable HEC-RAS or HEC-HMS install was found on the VM. Or the process ended without an exit code; it may have been stopped, so re-run it. |

**Settings that change the outcome**

- `RUN_MODELS`: when False, this test can never give Y. Every model with its inputs present is left blank for a reviewer.
- `RAS_VERSION` and `HMS_VERSION`: the preferred installed version. If it is not installed, the highest installed version is used. Each computed result's comment names the version it used.
- `POLL_SECONDS`: only how often progress is printed. It does not change any result.

**Known limits**

- Error words match whole words, so a line such as "0 errors" also counts. Read the log in the report's appendix before you overrule an N.
- A comment shows at most five error lines. The appendix shows the last 1,500 characters of each run's messages.

## 2. All events in the Scope of Work are represented

Checklist item: "All events in the Scope of Work are represented".

The setting is `EXPECTED_EVENTS` in section 1 of the notebook, a list such as `["10-yr", "25-yr"]`. It ships empty.

**What is read**

- HEC-HMS: the names of all runs in the project. An event is found if its text appears in any run name. The result is the same for every run in that project.
- HEC-RAS: the plan's own text only: the plan title, short identifier, flow title, and the lines of the flow file that begin with a letter (first 150 lines).

**How an event is matched** (case does not matter)

| Event as entered | Also matches |
|---|---|
| A return period, such as `10-yr`, `100 year` or `25yr` | The same years written with a space, hyphen, underscore or no separator, and the matching percent chance: 100 divided by the years, so `10%` for 10-yr and `1%` for 100-yr. |
| Any other text, such as `1%` | The same text anywhere in the text, so `1%` also matches `11%`. |

**Results**

| Result | When it happens |
|---|---|
| Y | Every event in the list is found. |
| N | At least one event is not found. The comment lists the missing ones. For HEC-RAS, it also says when an event appears only in another plan of the same project. Also N for a HEC-RAS plan whose flow file is missing, even when the list is empty. |
| blank | The list is empty. The comment gives the evidence for the reviewer: the HEC-RAS flow file name and title, or the HEC-HMS meteorologic model and control. |

**Known limits**

- The tool does not read the Scope of Work. It only matches text.
- Entries that are not return periods are matched as plain text, as described above.
- The events matrix in the report appears only when a list was entered.

## 3. Project Area in the Grant Agreement is represented

Checklist item: "Project Area in the Grant Agreement is represented".

**Settings**

- `PROJECT_AREA_SHP`: the Grant Agreement shapefile (`.shp`) path. If None, any referenced shapefile that exists passes. If set, only a shapefile with the same file name passes (case and punctuation are ignored).
- `MIN_COVERAGE`: 0.95 by default. It is used only by the footprint check.
- `MODE`: the footprint check runs only in `local` mode, on the VM. In `winrm` mode the notebook skips it and uses the reference check alone.

**Step 1: reference check (HEC-RAS and HEC-HMS)**

- HEC-RAS: the project's `.rasmap` file (the list of map layers) must name a shapefile, and that file must exist in the submission.
- HEC-HMS: the `.basin`, `.map` and `.hms` files must name a shapefile, and a file with that name must exist anywhere under the project folder.
- With no map layers or shapefiles at all, the result is N.

**Step 2: footprint check (HEC-RAS only, `local` mode, `PROJECT_AREA_SHP` set)**

- The model footprint is the area inside the 2D flow area perimeters, together with the outline around the cross-section and river centerline points. These come from the plan's geometry HDF (the geometry file stored in HDF format).
- Coverage is the share of the project area that lies inside the footprint. The result is Y when coverage is at least `MIN_COVERAGE`.
- A map is saved for each model and shown in the report.
- When the footprint check runs, a HEC-RAS model passes only if Step 1 and Step 2 both pass.

**Results.** The result is Y or N. It is blank only for a model marked "Not tested" (see below).

| Result | When it happens |
|---|---|
| Y | The reference check passes, and if the footprint check ran, coverage is at least `MIN_COVERAGE`. |
| N | No referenced shapefile exists (or the name does not match), or coverage is below `MIN_COVERAGE`. The comment lists the references found. |

If the footprint cannot be read (no geometry HDF, or no 2D area, cross-section or centerline data), the comment says "Footprint check unavailable" and the result is the reference check alone.

**Known limits**

- HEC-HMS gets the reference check only. There is no geographic check.
- The footprint check reads HEC-RAS 6.x geometry layouts. Other layouts are reported as unreadable, not guessed.
- Local mode needs `geopandas`, `h5py` and `matplotlib` (`conda install geopandas h5py matplotlib`).
- The footprint is the model's outline, not its wet area. If the model has no coordinate system, the shapefile is assumed to use the same one, and the comment says so.

## What the review does not check

- Checklist items other than the three above. Only the three test rows are written for each model. Template rows from the guideline text onward are copied unchanged.
- Whether a model is technically sound (calibration, input data, parameters), or whether results meet the Scope of Work beyond the tests above.
- Whether a blank result is correct. Every blank needs a reviewer's decision.

**What happens to a model that could not be tested**

- **Several VMs.** If a VM fails while testing a model, the model goes back for another VM to test, and the failed VM takes no more models. A model that no VM finishes is listed as "Not tested" in both the report and the workbook, with blank results and the comment "Not tested: ... Re-run this model." This also happens when no VM has the needed HEC program installed.
- **One VM.** A model that computes with errors is simply marked N. But if the tool itself fails partway (for example the connection to the VM drops), the notebook cell stops with that error. The report and workbook are written only after every model is tested, so none are written for that run; run the review again.
- **One VM, `RUN_MODELS = True`, no usable install.** The result is blank with the comment "No usable HEC-RAS install found on the VM; not executed" (or the HEC-HMS equivalent).
- **A VM that cannot be reached, or cannot list its software,** is dropped, and the remaining VMs run the review.

## Where the results appear

**The HTML report (`report.html`)**

- Summary: how many models pass every test, fail at least one, or need a reviewer.
- One section for HEC-HMS and one for HEC-RAS. Each model has a card with each test's comment and any map.
- A Scope of Work events matrix, only when a list was entered.
- "Items for the reviewer": every blank result.
- Appendix: projects found, the end of each run's log, and the environment (versions and settings).

**The checklist workbook (`..._REVIEWED.xlsx`, sheet "C - Modeling Review")**

| Column | Content |
|---|---|
| A | Item number. Each model gets three rows: C1 to C3, then C4 to C6, and so on. |
| B | "Hydraulic Model" (HEC-RAS) or "Hydrologic Model" (HEC-HMS). |
| C | Project and plan names (HEC-RAS), or model and simulation run names (HEC-HMS). |
| D | The checklist wording, copied from the template. |
| E | Included: Y, N, or blank for a reviewer. |
| F | Comment with the evidence. |

## Check it in the code

| Topic | Where to look |
|---|---|
| Finding HEC-RAS plans and their map layers | [inventory_ras.ps1](../src/load_balancer/powershell/inventory_ras.ps1#L12-L44) |
| Finding HEC-HMS runs and their map layers | [inventory_hms.ps1](../src/load_balancer/powershell/inventory_hms.ps1#L5-L28) |
| The three tests | [runs](../src/rubric_review/review.py#L208-L244), [area](../src/rubric_review/review.py#L247-L257), [events](../src/rubric_review/review.py#L260-L290), [per model](../src/rubric_review/review.py#L293-L322) |
| Y, N and blank rules | [compute result](../src/rubric_review/review.py#L200-L205), [overall result](../src/rubric_review/review.py#L74-L77) |
| Reading a finished compute (error lines, data_errors, plan HDF, DSS) | [poll_run.ps1](../src/load_balancer/powershell/poll_run.ps1#L46-L63) |
| Starting a compute | [start_run.ps1](../src/load_balancer/powershell/start_run.ps1) |
| Event matching | [events.py](../src/rubric_review/events.py#L7-L24) |
| Footprint check | [geo.py](../src/rubric_review/geo.py#L28-L81) |
| Several VMs, retries and "Not tested" | [fleet.py](../src/rubric_review/fleet.py#L109-L123), [leftovers](../src/rubric_review/fleet.py#L152-L166) |
| Single VM stops on error | [run_review](../src/rubric_review/review.py#L391-L417) |
| Workbook columns and rows | [checklist.py](../src/rubric_review/checklist.py#L16-L68) |
| Report sections | [summary](../src/rubric_review/report.py#L51-L68), [sections](../src/rubric_review/report.py#L82-L101) |
| Settings and their defaults | [notebook, section 1](../notebooks/rubric-fppg-deliverables-review.ipynb) |
