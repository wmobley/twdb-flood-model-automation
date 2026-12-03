# Scripts

Operator and installer scripts that are not part of the Python packages.

- `remote/` runs from the operator's machine against the DYNAMO VMs over WinRM: `deploy_rubric_review.py` installs or updates the rubric review on the VMs, `winrm_smoke_test.py` checks a connection.
- `windows/` runs on the VMs themselves: `Install-RubricReview.ps1` (machine-wide rubric review install, desktop shortcut), `Install-ModelingWorkstation.ps1` (HEC-RAS, HEC-HMS, QGIS, Miniforge from `configs/windows/modeling-workstation.json`), `Set-RubricReviewIconPosition.ps1`, and the shortcut icon with the script that draws it.

The PowerShell scripts that stage, start, poll, and stop a model run ship inside the package at `src/load_balancer/powershell/` because the sessions upload them to the VMs.
