# Configuration

**Looking for the TWDB checklists?** They are in [`rubrics/`](rubrics/). The rest of this folder is settings used by the code.

This directory contains small, reviewable configuration files for local development and future model-run coordination.

Keep credentials out of configuration files. Use `.env.example` as the list of local environment variables and keep real values in an approved secret store.

`rubrics/` holds the TWDB review checklist workbooks. `FPPG_Project_Deliverables Checklist_FINAL.xlsx` is the template the rubric-review notebook and tests read; its model names are examples and are never matched by name. The other two workbooks are reference copies of related TWDB checklists.

`windows/modeling-workstation.json` is the reviewed software release catalog for
the Windows workstation installer. Keep publisher checksum sources and installer
evidence with each release; see [workstation setup](../docs/developer/windows-workstation-setup.md)
for maintenance and validation requirements.
