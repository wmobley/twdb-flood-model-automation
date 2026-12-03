# TWDB Flood Model Automation

Repository scaffold for the TWDB Flood Model Process program.

## Layout

| Entry | Kind | What it holds |
|---|---|---|
| `src/load_balancer/` | code | Coordinates model runs on the DYNAMO VMs: run configuration, VM sessions (WinRM, SSH, local), the PowerShell compute scripts the sessions upload, the VM pool, and Tapis Files transfer. |
| `src/rubric_review/` | code | Applies the TWDB modeling review checklist to every plan and run in a submission, sharing the work across the pool; writes the report and the filled checklist workbook. |
| `notebooks/` | code | The reviewer-facing rubric review notebook. |
| `deconstructed-notebooks/` | code | Processing steps being made reusable (flood depth maps). |
| `scripts/` | code | Operator-side deploy scripts (`remote/`) and the installers that run on the VMs (`windows/`). |
| `tests/` | code | pytest suites for both packages and a Pester suite for the workstation installer. |
| `configs/` | inputs | Example run configuration, the TWDB checklist workbooks the review reads, and the Windows software catalog. |
| `models/` | inputs | Model packages for development and testing. Archives are git-ignored; only READMEs are committed. |
| `docs/` | docs | Architecture, user guide, workstation setup, and dated design documents under `docs/design/`. |
| `project/` | records | Plan, contract pointer, decisions, meetings, presentations, deliverables, and archive, each with metadata. |
| `run-outputs/` | scratch | Every run's outputs and logs. Git-ignored; accepted results are copied to `project/deliverables/<task>/`. |
| `pyproject.toml`, `environment.yml` | setup | The package definition with its extras, and the conda environment the VM installer builds. |
| `.cache/` | scratch | Regenerable tool state (editable-install metadata, pytest cache). Git-ignored apart from its placeholder. |

## Current status

The rubric-review notebook stages a model submission on the eight DYNAMO Windows VMs over WinRM, runs every HEC-RAS plan and HEC-HMS run through the checklist tests, and writes a report and a filled checklist workbook. The repository does not yet provision TACC infrastructure, register components with DYNAMO, or expose the load balancer as a service; see [docs/design/2026-11-04-hecras-compute-architecture.md](docs/design/2026-11-04-hecras-compute-architecture.md) for that target.

## Development setup

For Windows modeling software, see the [workstation setup guide](docs/windows-workstation-setup.md).
It covers Miniforge Python/Conda, QGIS LTR, and one stable HEC-RAS/HEC-HMS version per major family.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[test]'
pytest
```

The first executable boundary is the YAML run configuration loader:

```bash
python - <<'PY'
from load_balancer import load_run_config

config = load_run_config("configs/example-run.yaml")
print(config.name, config.model_family, config.concurrency)
PY
```

## Project records

Use `YYYY-MM-DD-short-title.ext` for dated records. Presentations and deliverables should have a nearby `metadata.yaml` or README describing the contract task, owner, status, reviewers, and source information. Do not commit credentials, private model archives, restricted SharePoint exports, or signed contract records unless their publication status is approved.

## Architecture

The target operating model is documented in [docs/architecture.md](docs/architecture.md). It follows the kickoff concept of a model run coordinated by a load balancer, explored and documented through Deconstructed Notebooks, and reviewed through Jupyter notebooks.
