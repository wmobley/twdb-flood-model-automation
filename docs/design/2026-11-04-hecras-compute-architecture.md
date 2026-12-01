# HEC-RAS Compute Architecture: RDP and Dynamo Paths

2026-11-04 · William Mobley · Status: In Review

## Purpose and Scope

TWDB modelers reach HEC-RAS on the eight DYNAMO Windows VMs by two paths: an interactive Remote Desktop session on one VM (available today), and a batch submission through DYNAMO that a load balancer fans out across all eight VMs (the target design). This document describes both so the project team, TACC operators, and TWDB reviewers can agree on components, ownership, and the gaps before the batch path is built.

- **Path 1, interactive RDP:** one modeler, one VM, the HEC-RAS GUI. No new software; the walkthrough and quick-start video already exist in this repository.
- **Path 2, DYNAMO batch:** the modeler submits a model package in the DYNAMO web app. DYNAMO's ensemble manager starts a Tapis Workflow, the workflow hands the package to the load balancer, and the load balancer runs each HEC-RAS plan on whichever VM is free.

## Shared Infrastructure

Both paths end on the same eight Windows VMs at TACC, each with every supported HEC-RAS family installed, so a model that runs interactively on one VM runs unchanged under the batch path.

| Component | What it is | Used by |
|---|---|---|
| DYNAMO VM fleet | `dynamo.tacc.utexas.edu` (129.114.61.25, larger VM, separate subnet) plus `dynamo02` to `dynamo08.tacc.utexas.edu` (129.114.100.122 to .128). Windows, HEC-RAS 3.1.3, 4.1.0, 5.0.7, 6.6, 7.0.2 and HEC-HMS under `C:\Program Files (x86)\HEC\`. | Both paths |
| Remote Desktop (TCP 3389) | Windows Remote Desktop Connection to one VM. The quick-start video and recording script live in the repo under `output/`. | Path 1 |
| WinRM (TCP 5985, NTLM) | PowerShell remoting used by the fleet runner to stage files, start, poll, and stop HEC-RAS compute. Open from the project Mac to all eight VMs. | Path 2 |
| SSH (TCP 22, TACC MFA) | Alternate automation channel with keyboard-interactive password plus TACC token. Supported in the repo's `load_balancer.remote` module; not used by the fleet run. | Path 2 (alternate) |
| Accounts | Interactive users get individual Windows accounts from the DYNAMO administrator. Automation uses the shared domain account `production\dynamo`. | Both paths |
| Identity for web services | Tapis OAuth2, `portals` tenant at `https://portals.tapis.io`. DYNAMO (MINT), the ensemble manager, and Tapis Workflows all validate Tapis JWTs. | Path 2 |
| Model storage on the VM | Per-VM local disk. Interactive work lands under the user's profile; the fleet stages the submission zip to the same path on every VM (for example `C:\Users\dynamo\rubric-review\models-<date>\`). No shared network volume today. | Both paths |
| Model intake | Submitted model packages arrive as zips from SharePoint and are downloaded manually. | Both paths |
| PowerShell job scripts | `stage_models.ps1`, `start_run.ps1`, `poll_run.ps1`, `stop_run.ps1`, and three read-only inventory scripts under `load_balancer/powershell/`. Compute is launched detached via `Win32_Process.Create` so a dropped connection does not kill the run. | Path 2 |

## Architecture 1: Interactive HEC-RAS over Remote Desktop

A modeler from Texas Water Development Board opens a Remote Desktop session to one assigned VM and works in the HEC-RAS GUI exactly as on a local workstation; nothing in this path is automated, and the VM is the unit of capacity. This is how the test models were first verified and it stays the right path for model editing, debugging a failed plan, and RAS Mapper work.

![Path 1: Remote Desktop to one VM](images/2026-11-04-hecras-compute-architecture-path1-rdp.svg)

The modeler's PC is only a display; the model, the HEC-RAS process, and the results all live on the one assigned VM.

### Components

| Component | Role | Owner |
|---|---|---|
| Modeler's Windows PC or Mac | Runs the Remote Desktop client | TWDB / UT |
| Assigned DYNAMO VM | One of the eight. Hosts the session, the HEC-RAS GUI, and the working copy of the model. | TACC |
| Windows account | Individual account issued by the DYNAMO administrator. Username format confirmed 2026-12-01: `<account>@production.tacc.utexas.edu`. MFA behavior is still to be confirmed with TACC. | TACC |
| Model package | Zip downloaded from SharePoint on the modeler's PC and copied into the session, or downloaded inside the session. | TWDB |
| Results | Plan HDF, `.bco` logs, and RAS Mapper outputs on the VM's local disk, next to the project. | Modeler |

### Flow

1. Modeler opens Remote Desktop Connection, enters the assigned hostname (for example `dynamo02.tacc.utexas.edu`), and connects.
2. Windows prompts for the DYNAMO account; the modeler authenticates (MFA step to be confirmed) and checks the certificate against what the administrator published.
3. Modeler downloads the model zip from SharePoint.
4. Inside the session the modeler extracts the zip to a working folder, opens the `.prj` in the matching HEC-RAS version, and runs plans from the GUI.
5. Results stay on the VM. The modeler reviews them in RAS Mapper or copies them back through the RDP clipboard or drive redirection.
6. Modeler saves work and closes the RDP window. The session disconnects; HEC-RAS keeps running if a compute is in progress. The modeler signs out only when finished and never shuts the VM down.

**Limits.** One modeler per VM at a time, no queue, no record of what was run, and results are not collected anywhere central. Session disconnects mid-compute are safe, but a signed-out session ends the GUI's compute. Interactive sessions and batch jobs share the same CPU, so a long interactive 2D run on a VM slows any batch plan the load balancer places there.

## Architecture 2: DYNAMO Batch Submission across the Eight VMs

The modeler never touches a VM: they submit a model package in DYNAMO, DYNAMO's ensemble manager starts a Tapis Workflow, the workflow hands the package to a load-balancer service, and the load balancer runs each plan on the next free VM over WinRM. The VM fleet becomes one pool of capacity with a queue, a run record, and collected outputs.

![Path 2: DYNAMO to Tapis Workflow to load balancer to eight VMs](images/2026-11-04-hecras-compute-architecture-path2-dynamo.svg)

Only the load balancer talks to Windows; everything above it is Tapis-authenticated HTTP, and only the load balancer holds the VM credential.

### Components

| Component | Role | Status | Owner |
|---|---|---|---|
| DYNAMO web app (`https://mint.tacc.utexas.edu`) | Login with TACC credentials via Tapis OAuth2. Modeler picks the registered HEC-RAS entry, attaches the model package, selects plans, and submits. Shows run status and output links. | Exists; HEC-RAS not yet registered | DSO / MINT |
| Model Catalog API + Hasura | Holds HEC-RAS as a registered model: one Setup per supported RAS version with parameters for the package location and plan list. | Exists; entries to add | DSO / MINT |
| Ensemble Manager (`POST /v1/executions`) | Records the execution, mints a bounded per-run credential, and launches the Tapis Workflow pipeline for the run. Today it submits Tapis Jobs to Lonestar6; a workflow launcher is the new piece. | Exists; workflow path to add | DSO / MINT |
| Tapis Workflows (`portals` tenant) | Pipeline of four tasks: submit to the load balancer, wait for a terminal state, collect outputs to Tapis Files, publish and signal DYNAMO. Runs on Tapis infrastructure, so no HEC-RAS or Windows dependency. | To build | This project |
| Load-balancer API | HTTP service (FastAPI, Tapis Bearer auth, same convention as other DSO APIs) that owns the VM pool: stages the package, discovers plans, keeps a pull queue with one worker per VM, requeues a plan once if a VM fails, and withdraws that VM. Built from the repo's `load_balancer/` boundary and the proven `load_balancer.fleet` pool and `rubric_review.fleet` queue logic. Holds the VM automation credential; callers never see it. | Fleet logic exists in a notebook; service to build | This project |
| Tapis Files storage system | Where the submitted package lands and where outputs are written back. Replaces the manual SharePoint download. | To configure (Corral or a TACC volume) | TACC / this project |
| Eight DYNAMO VMs | Execute HEC-RAS via the PowerShell scripts over WinRM 5985: `stage_models.ps1`, `start_run.ps1` (detached), `poll_run.ps1`, `stop_run.ps1`. | Exists | TACC |
| CKAN and STAC | Output dataset and spatiotemporal index for each completed run, following the Modflow suite pattern. | Exists; schema to define | DSO |

### Flow

1. Modeler signs in to DYNAMO with TACC credentials and opens the HEC-RAS model entry for the needed version.
2. Modeler attaches the model package (upload to Tapis Files or a path already there), selects plans or all plans, and submits. The UI calls the ensemble manager with the modeler's Tapis token.
3. The ensemble manager validates the token, records the execution, mints a per-run credential whose lifetime covers the expected walltime, and starts the Tapis Workflow with the package URI, RAS version, plan list, and run id.
4. Workflow task 1 (submit) calls the load-balancer API with the package URI and plans and receives a run id.
5. The load balancer downloads the package once, stages it in parallel to every healthy VM at the same path, runs discovery on the first VM, and enqueues one work unit per plan.
6. Each VM worker pulls the next plan, launches compute detached, polls the stage (preprocess, solve) every few seconds, and fetches the plan HDF and logs when done. A VM error returns the plan to the queue once and removes that VM from the pool. Untested plans are reported, never dropped.
7. Workflow task 2 (wait) polls the load balancer's run status and forwards per-plan progress to DYNAMO, so the modeler sees models complete out of total and which VM is running which plan.
8. Workflow task 3 (collect) copies outputs from the load balancer into the run's folder on Tapis Files.
9. Workflow task 4 (publish) creates the CKAN dataset and STAC item and signals the ensemble manager that the execution is complete, with links. The per-run credential is revoked.
10. Modeler reviews status, per-plan outcomes with the VM that ran each, and output links in DYNAMO. Failed plans can be opened on a VM over RDP (Path 1) for debugging.
