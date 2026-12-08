# 2026-12-08: A front page for TWDB readers, and the project records published in the repository

**Choice.** Organize the repository for TWDB colleagues who do not use GitHub much. The README now starts with an "I
want to…" table that links straight to each record, guide and notebook. The project records (contract,
presentations, deliverables) are public and live in the repository under `project/`. The top level is down from nine
folders to seven, and developer material moves out of the reader's path.

**Owner/approver.** Will Mobley, 2026-12-08. The committed records (the two decks and the 2026-11-03 review) were
approved as public, and so was the contract, which is now committed.

**What changed.**

| Before | After | Why |
|---|---|---|
| README: developer layout table and setup | README: "Start here" table, GitHub tips, plain folder table; layout and setup in `CONTRIBUTING.md` | The first page a TWDB reader sees should answer "where is X", not describe egg-info and pytest caches. |
| Contract PDFs git-ignored; only `contract/metadata.yaml` committed | Both contract PDFs committed; `access: public` | TWDB readers had no way to reach the contract from the repository. |
| Decks and the 2026-11-03 review marked `internal` / `project-review` | `access: public` | Approved as public. |
| `Kickoff-10-8.pptx`, `updates-2026-10-23/TWDB-Updates-2026-10-23.pptx` and their metadata | `2026-10-08-kickoff.pptx`, `2026-10-23-project-update.pptx`, each with a PDF copy (exported with PowerPoint) and a `.metadata.yaml` beside it | Dated names; a folder holding one deck was an extra click. GitHub doesn't preview pptx; the PDFs open in the browser. |
| RDP quick-start PDF and video git-ignored (secrets review not cleared) | Committed with their build script and metadata | The shared account the review flagged was deleted; the owner approved publishing both as they are, including one example VM hostname and the two-factor banner on the video's login screen. |
| Task-3 review: `report.html` and the workbook | Adds `report.pdf`, printed from the HTML | GitHub shows HTML as source code; a PDF opens in the browser. |
| `project/plan.md` ("Initial scaffold") | `project/status.md`, status by contract task | The plan was stale; TWDB tracks the work by contract task. |
| `deconstructed-notebooks/flood-depth-maps/` | `notebooks/flood-depth-maps/` | The folder held scripts, not notebooks, and readers look for analysis under `notebooks/`. |
| `models/README.md` | removed; `models/` stays git-ignored and is created on demand | On GitHub the folder looked like it should contain models. The notebook's error message already names the folder when no zip is found. |
| `docs/architecture.md`, `docs/windows-workstation-setup.md`, `docs/design/` | `docs/developer/` | `docs/` now holds what reviewers read: the user guide and the new "what the review checks" page. |

**Not changed.** `src/`, `scripts/` and `configs/rubrics/` stay where they are: the notebook, the tests and the VM
installer use those paths, so moving them would need a redeploy of all eight VMs. The quick-start screenshots
stay git-ignored (they show a reviewer's profile path); only the finished PDF is committed. Dated design documents and earlier decision
records keep the paths they were written with.

**Alternatives considered.**
- Records on UT Austin SharePoint, with metadata pointers in Git. Dropped: the only place available without a new
  site was a personal OneDrive, whose links expose the owner's account name.
- Moving all code under one folder. Rejected: it fights the Python src layout and the VM install paths.
- A GitHub Pages portal. Deferred: the README table and PDF copies cover the need without a site to maintain.
