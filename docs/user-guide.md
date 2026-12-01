# User guide

## Finding the main pieces

- Start with `models/` for model inputs (private submissions stay out of the repo).
- Use `load_balancer/` for VM sessions, the PowerShell compute scripts, and the fleet pool.
- Use `rubric_review/` for the checklist tests, the work queue, and the report and workbook writers.
- Use `notebooks/` for reviewer-facing analysis; `notebooks/rubric-fppg-deliverables-review.ipynb` runs the checklist over the DYNAMO VMs.
- Use `deconstructed-notebooks/` to inspect or document one processing step.
- Use `configs/` for run configuration, the Windows software catalog, and the TWDB checklist templates (`configs/rubrics/`).
- Use `run-outputs/` as scratch for runs; it is git-ignored. Copy accepted results into `project/deliverables/<task>/` with a `metadata.yaml`.
- Use `project/` for the plan, contract pointer, presentations, meetings, decisions, deliverables, and archive.

Do not commit credentials or restricted model archives. Record the approved external source in project metadata when a file cannot be stored in GitHub.

## Moving models and outputs through Tapis Files

Instead of uploading a zip to every VM through the remote session, each VM can download it from Tapis Files (system `ls6`) and upload its outputs back:

```python
from getpass import getpass
from load_balancer import Fleet, TapisFiles, mint_token

token = mint_token("<tacc-username>", getpass("TACC password: "))  # runs on your machine; only the token goes to the VMs
tapis = TapisFiles()                                                # system ls6 on https://portals.tapis.io
root = fleet.stage_from_tapis(tapis, "<input path>/models.zip", r"C:\work\models", token)
fleet.publish_to_tapis(tapis, "<output dir>", r"C:\work\results", token, "outputs.zip")  # <output dir>/<vm>-outputs.zip
```

The token expires (the default is hours), so mint a new one for long runs. `Fleet.stage` (upload through the session) still works. The input and output locations on `ls6` are not yet decided, so use the paths TACC gives you.
