# TWDB Flood Model Automation

The University of Texas at Austin is building tools that help the Texas Water Development Board (TWDB) review
flood-model submissions. A notebook running on the DYNAMO Windows virtual machines at TACC finds every HEC-RAS plan
and HEC-HMS run in a submission, applies the modeling-review tests of TWDB's FPPG Project Deliverables Checklist, and
writes a report and a filled-in checklist workbook. The work is done under TWDB contract No. 2601793064
(October 2026 to January 2028).

## Start here

| I want to… | Go to |
|---|---|
| See where each contract task stands | [Project status](project/status.md) |
| Read the contract | [Contract No. 2601793064, 2026-09-17 update (PDF)](project/contract/2026-09-17-twdb-contract-2601793064-update.pdf); the first version is beside it in [project/contract/](project/contract/) |
| Open a presentation | [project/presentations/](project/presentations/) |
| Read meeting notes | [project/meetings/](project/meetings/) |
| Get a delivered report or guide | [project/deliverables/](project/deliverables/), by contract task |
| Read the latest review report | [2026-11-03 review of SwissAlpine_2D (PDF)](project/deliverables/task-3/2026-11-03-8-vm-rubric-review/report.pdf) |
| Sign in to a DYNAMO VM with Remote Desktop | [RDP quick start (PDF)](project/deliverables/task-1/dynamo-rdp-quick-start/dynamo-windows-rdp-quick-start.pdf) and its [short video](project/deliverables/task-1/dynamo-rdp-quick-start/dynamo-windows-rdp-quick-start.mp4) |
| Run a model review on a DYNAMO VM | [User guide](docs/user-guide.md) |
| Understand what the review checks | [What the review checks](docs/what-the-review-checks.md) |
| Read the review notebook | [rubric-fppg-deliverables-review.ipynb](notebooks/rubric-fppg-deliverables-review.ipynb) |
| Find the TWDB checklist templates | [configs/rubrics/](configs/rubrics/) |
| Make flood-depth maps from HEC-RAS results | [notebooks/flood-depth-maps/](notebooks/flood-depth-maps/) |
| Work on the code | [CONTRIBUTING.md](CONTRIBUTING.md) |

## Finding your way on GitHub

- The list of folders above this page is the whole repository. To read results or run a review you need only
  `project/`, `docs/` and `notebooks/`. The other folders hold the code and its settings.
- Press `t` on any repository page to search for a file by name.
- Markdown pages, PDFs and notebooks open in the browser. Notebooks show as read-only pages with the output from
  the last time they were saved. Excel and PowerPoint files don't preview (each deck and report
  also has a PDF copy): open the file and use the **Download raw file** button at the top right of the file view.
- To report a problem or ask a question, use the **Issues** tab.

## What's in each folder

| Folder | What it holds | Who needs it |
|---|---|---|
| [`project/`](project/) | The contract, status by contract task, presentations, meeting notes, deliverables, and decision records | Everyone |
| [`docs/`](docs/) | The user guide and what the review checks; architecture and design documents in `docs/developer/` | Reviewers; developers |
| [`notebooks/`](notebooks/) | The review notebook and the flood-depth map scripts | Reviewers and analysts |
| [`configs/`](configs/) | The TWDB checklist templates (`rubrics/`), an example run configuration, and the Windows software list | Reviewers (checklists); developers |
| [`scripts/`](scripts/) | Installers and deploy scripts for the DYNAMO VMs | Administrators |
| [`src/`](src/) | The Python code behind the notebook | Developers |
| [`tests/`](tests/) | Automated tests | Developers |

The files below the folders (`pyproject.toml`, `environment.yml`, `LICENSE` and the rest) are setup and policy files.
You can ignore them unless you work on the code.
