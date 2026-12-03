# Architecture

The repository follows the four technical areas of the 2026-10-08 scaffold, with project records beside them:

1. `models/` holds model packages for development and testing. The TWDB test models are private and are not committed.
2. `src/load_balancer/` coordinates model runs on the DYNAMO Windows VMs: run configuration (`config.py`), VM sessions over WinRM, SSH, or locally on the VM (`winrm.py`, `remote.py`, `local.py`), the bundled PowerShell scripts that stage, start, poll, and stop HEC-RAS and HEC-HMS compute (`powershell/`), and the VM pool (`fleet.py`: `DYNAMO_HOSTS`, `Fleet`), and Tapis Files transfer (`tapis.py`: `TapisFiles`, `mint_token`; `Fleet.stage_from_tapis` and `Fleet.publish_to_tapis` run `fetch_models.ps1` and `publish_outputs.ps1` so each VM downloads its package from, and uploads outputs to, the Tapis system `ls6` over HTTPS instead of receiving them through the remote session).
3. `src/rubric_review/` applies the TWDB modeling review checklist to every plan and run found in a submission, using sessions from `load_balancer`: discovery and the three checklist tests (`review.py`), the work queue that shares plans across a pool (`fleet.py`), and the workbook, HTML report, map, and progress writers.
4. `deconstructed-notebooks/` documents individual processing steps (for example the flood-depth map scripts) before they become reusable code, and `notebooks/` turns model outputs into reviewer-facing analysis.

Supporting locations: `configs/` holds run configuration, the Windows software catalog, and the TWDB checklist templates under `configs/rubrics/`; `scripts/` holds operator scripts (workstation installer, WinRM smoke test); `run-outputs/` is the single git-ignored scratch area for runs; accepted results and deliverables move to `project/deliverables/<task>/` with a metadata file.

The target operating model is described in [docs/design/2026-11-04-hecras-compute-architecture.md](design/2026-11-04-hecras-compute-architecture.md): an interactive Remote Desktop path to one VM, and a batch path in which DYNAMO's ensemble manager starts a Tapis Workflow that hands a model package to a load-balancer service built from `src/load_balancer/`, which runs each plan on the next free VM. DYNAMO registration, Tapis Workflows, and CKAN/STAC publication remain future boundaries until their requirements are confirmed.
