# 2026-12-03: Move the packages under `src/` and clear the repository root

**Choice.** Adopt the src layout for the two Python packages and remove everything from the repository root that is not project structure, so a reader can take the root in at a glance. This revises the 2026-10-08 scaffold decision that placed `load_balancer/` at the root, and the 2026-11-04 cleanup that added `rubric_review/` beside it.

**What changed.**

| Before | After | Why |
|---|---|---|
| `load_balancer/`, `rubric_review/` at the root | `src/load_balancer/`, `src/rubric_review/`; `package-dir` set in `pyproject.toml` | Two package folders among nine other folders gave no visual cue which were code. Import names and the editable install are unchanged. |
| `twdb_flood_model_automation.egg-info/`, `.pytest_cache/` at the root | `.cache/` (git-ignored except `.cache/.gitkeep`) via `egg_base` and pytest `cache_dir` in `pyproject.toml` | Regenerable tool state now lands in one hidden folder. Setuptools needs the folder to exist before an editable install, hence the committed placeholder. |
| `uv.lock` committed | removed | Nothing read it: the README, CI, and the VM installer all install with pip or conda, and the two scripts that use uv run with `--no-project`. |
| `AGENTS.md`, `.codex/` untracked | git-ignored with `CLAUDE.md` and `.claude/` | Personal assistant configuration, not project content. `AGENTS.md` duplicates `CLAUDE.md`. |
| `configs/plans/README.md` | removed | An empty placeholder; the folder returns when a plan exists. |
| `docs/design/2026-11-04-hecras-compute-architecture.pdf` untracked | committed | The design README already listed it as part of the document. |
| no `scripts/README.md` | added | Says which scripts run on the operator's machine and which on the VMs. |
| README listed "four primary technical areas" (and named five) | one table of every top-level entry, marked code, inputs, docs, records, scratch, or setup | The root is now self-describing. |

**Code touched by the move.** `pyproject.toml` (`package-dir`), the `sys.path` fallbacks in `notebooks/rubric-fppg-deliverables-review.ipynb` and `scripts/remote/deploy_rubric_review.py` (now insert `REPO / "src"`), and the path mentions in `docs/architecture.md`, `docs/user-guide.md`, and `notebooks/README.md`. Earlier design documents keep their historical paths.

**Alternatives considered.** Leaving the packages at the root and only trimming files was rejected because the folder count, not the file count, was what made the root hard to read. Adopting uv as the project's installer (and keeping the lockfile) was rejected because the VMs install through conda and CI through pip; one more tool would not simplify anything.

**Approver.** Will Mobley, in session, 2026-12-03.

**Impact.** No import changes. Fresh clones, CI, and `Install-RubricReview.ps1` run `pip install -e .` as before. The VMs pick up the new layout on their next `git pull`; the installed editable package resolves the moved files by path, so the rubric review must be reinstalled there (`deploy_rubric_review.py`) rather than only pulled. The rule against adding `tests/rubric_review/__init__.py` still holds: pytest would still put `tests/` ahead of the installed package on `sys.path`.
