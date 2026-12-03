# User guide

## Finding the main pieces

- Start with `models/` for model inputs (private submissions stay out of the repo).
- Use `src/load_balancer/` for VM sessions, the PowerShell compute scripts, and the fleet pool.
- Use `src/rubric_review/` for the checklist tests, the work queue, and the report and workbook writers.
- Use `notebooks/` for reviewer-facing analysis; `notebooks/rubric-fppg-deliverables-review.ipynb` runs the checklist over the DYNAMO VMs.
- Use `deconstructed-notebooks/` to inspect or document one processing step.
- Use `configs/` for run configuration, the Windows software catalog, and the TWDB checklist templates (`configs/rubrics/`).
- Use `run-outputs/` as scratch for runs; it is git-ignored. Copy accepted results into `project/deliverables/<task>/` with a `metadata.yaml`.
- Use `project/` for the plan, contract pointer, presentations, meetings, decisions, deliverables, and archive.

Do not commit credentials or restricted model archives. Record the approved external source in project metadata when a file cannot be stored in GitHub.

## Running the rubric review on a DYNAMO VM

Every DYNAMO VM has the review notebook installed for all users. You need your own VM account, signed in through
Remote Desktop with two-factor login, as in the Windows RDP quick start under `project/deliverables/task-1/`.

1. Double-click **TWDB Rubric Review** on the desktop: the blue checklist icon, placed in the top-right corner each
   time you sign in. JupyterLab opens your own copy of the notebook from
   `%USERPROFILE%\twdb-review`, and the launcher creates the folder `%USERPROFILE%\twdb-review\models`.
2. Inside your Remote Desktop session, download the model submission zip from SharePoint into
   `%USERPROFILE%\twdb-review\models`, or copy it there from your own computer. Keep only one zip in that folder.
   The zip has to be on the VM: a path on your own computer does not work.
3. In section 1, leave `LOCAL_MODELS_ZIP = None` to use the zip in that folder, or set it to the zip's full path, for
   example `Path.home() / "Downloads/<submission>.zip"`. Set `EXPECTED_EVENTS` to the Scope of Work events, or leave
   it empty to review the events by hand. `MODE` is already `"local"`.
4. Run all cells. The models are extracted to `%USERPROFILE%\rubric-review\models-<date>` and every HEC-RAS plan and
   HEC-HMS run is computed one after another. A large 2D plan can take 10 to 25 minutes.
5. Open the report and checklist workbook from `%USERPROFILE%\twdb-review\run-outputs\rubric-review\<date>-<vm>\`.

While a review is computing you can close the Remote Desktop window: disconnecting keeps it running. Signing out
stops it. One review per VM at a time is best, since plans compete for the same CPU.

Your notebook copy is made the first time you open the shortcut. When an administrator installs a newer version, the
shortcut renames your copy to `rubric-fppg-deliverables-review.previous.ipynb` and opens the new one, so copy any
settings you changed across from the previous file.

### Installing or updating it on the VMs (administrators)

`scripts/windows/Install-RubricReview.ps1` installs Miniforge for all users from the pinned workstation catalog, a
read-only clone of this repository, and the `environment.yml` environment under `C:\ProgramData\twdb-review`, then adds
the desktop shortcut. Rerunning it updates the repository and the environment. From your own machine, over WinRM and
the VPN:

```bash
python scripts/remote/deploy_rubric_review.py --hosts dynamo04   # one VM first
python scripts/remote/deploy_rubric_review.py                    # all eight
```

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
