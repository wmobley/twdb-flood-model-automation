# Contributing

This page is for people working on the code. Readers who want results, records or the review itself should start at
the [README](README.md).

## Layout

| Entry | Kind | What it holds |
|---|---|---|
| `src/load_balancer/` | code | Coordinates model runs on the DYNAMO VMs: run configuration, VM sessions (WinRM, SSH, local), the PowerShell compute scripts the sessions upload, the VM pool, and Tapis Files transfer. |
| `src/rubric_review/` | code | Applies the TWDB modeling review checklist to every plan and run in a submission, sharing the work across the pool; writes the report and the filled checklist workbook. |
| `notebooks/` | code | The reviewer-facing rubric review notebook, and `flood-depth-maps/`, processing steps being made reusable. |
| `scripts/` | code | Operator-side deploy scripts (`remote/`) and the installers that run on the VMs (`windows/`). |
| `tests/` | code | pytest suites for both packages and a Pester suite for the workstation installer. |
| `configs/` | inputs | Example run configuration, the TWDB checklist workbooks the review reads (`rubrics/`), and the Windows software catalog. |
| `docs/` | docs | Reviewer guides at the top; architecture, workstation setup, and dated design documents under `docs/developer/`. |
| `project/` | records | The contract, status by contract task, presentations, meetings, deliverables, decisions, and archive, each with metadata. |
| `models/` | inputs | Not in Git: create it yourself. Model zips for development and testing; the notebook's default models folder in a checkout. |
| `run-outputs/` | scratch | Every run's outputs and logs. Git-ignored; accepted results are copied to `project/deliverables/<task>/` with a `metadata.yaml`. |
| `pyproject.toml`, `environment.yml` | setup | The package definition with its extras, and the conda environment the VM installer builds. |
| `.cache/` | scratch | Regenerable tool state (editable-install metadata, pytest cache). Git-ignored apart from its placeholder. |

Do not move `src/`, `scripts/` or `configs/rubrics/` without planning a VM redeploy: the notebook, the tests and the
VM installer use those paths.

## Development setup

For Windows modeling software, see the [workstation setup guide](docs/developer/windows-workstation-setup.md).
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

The target operating model is in [docs/developer/architecture.md](docs/developer/architecture.md).

## Project records

Records (contract, presentations, meeting notes, deliverables) are committed under `project/`, each with a
`metadata.yaml` giving its title, date, contract tasks, status, owner, reviewers, access and source. Use
`YYYY-MM-DD-short-title.ext` for dated records. Add a PDF copy of any record GitHub can't preview (HTML reports, for
example) so readers can open it in the browser.

Do not commit credentials, account names, VM hostnames or IP addresses, or private model archives. The repository is
public.

## Before opening a pull request

1. Run `pytest`.
2. Describe any model or environment assumptions.
3. Add or update project metadata when changing a presentation or deliverable.
4. Keep the layout table above and the folder table in the README current when adding a folder.

Changes that affect project scope, contract deliverables, external integrations, or publication status should be
recorded in `project/decisions/`.
