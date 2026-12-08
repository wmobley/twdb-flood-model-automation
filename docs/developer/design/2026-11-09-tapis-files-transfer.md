# Tapis Files for Model and Output Transfer

2026-11-09 · William Mobley · Status: Implementing

## Objective

Move model packages and review outputs between TACC Corral and the DYNAMO Windows VMs through Tapis Files, instead of through the operator's machine and the SSH/WinRM session.

## User need

Today the notebook uploads each model zip to every VM over the remote session (`Fleet.stage` → `session.upload`), so the zip crosses the operator's network once per VM and results come back the same way. Path 2 (DYNAMO → Tapis Workflow → load balancer) has no operator machine at all, so it needs a transfer mechanism that is independent of one. The compute-architecture spec already assumes a Tapis Files system on Corral for this.

## Current code/system summary

- `load_balancer/fleet.py:58` `Fleet.stage` uploads a local zip to each VM in parallel with `session.upload`, then runs `stage_models.ps1` (expand to a fresh scratch folder) and checks that all VMs report the same root and file count.
- `load_balancer/remote.py:113`, `winrm.py:~73`, and `local.py` each implement `upload`; `run_script` uploads a PowerShell file and runs it with `-Param value` arguments (`_check_arg` guards quoting).
- Outputs are read back through the session; there is no Tapis integration in code today.
- The VMs can make outbound HTTPS requests (confirmed by the project owner, 2026-11-09).

## Proposed design

Each VM pulls its own input from Tapis Files and pushes its own output to Tapis Files over HTTPS, using a short-lived Tapis JWT. The operator machine (or, in Path 2, the load balancer) only starts the transfer and checks the result.

1. **`fetch_models.ps1`** — params `BaseUrl`, `SystemId`, `Path`, `Dest`, `Token`. Downloads `GET {BaseUrl}/v3/files/content/{SystemId}/{Path}` to a temp zip, expands it as `stage_models.ps1` does today, deletes the zip, and prints the same JSON (`root`, `fileCount`). Optionally verifies a `Sha256` param.
2. **`publish_outputs.ps1`** — params `BaseUrl`, `SystemId`, `Path`, `Source`, `Token`. Zips the output folder and uploads it to `{SystemId}/{Path}` through the Tapis Files insert endpoint, then prints the uploaded name and byte size.
3. **Session API** — `stage_from_tapis` and `publish_to_tapis` on `Fleet` call the scripts above on every VM. Existing `Fleet.stage` (SFTP/WinRM upload) stays as a fallback and for local testing.
4. **Token handling** — the token is passed as a script argument, validated by `_check_arg`, never logged, and never written to disk on the VM. Because command lines can be visible in process listings, the implementation will prefer an environment variable or stdin over a command-line argument if the session type allows it (to be settled in review).
5. **Retries** — downloads and uploads retry transient HTTP errors (5xx, connection reset) a few times with backoff; a 401/403 fails immediately.

The same two scripts serve Path 2: the load balancer calls them with the workflow's package URI instead of the notebook calling them.

## Files likely affected

- New: `load_balancer/powershell/fetch_models.ps1`, `load_balancer/powershell/publish_outputs.ps1`
- Changed: `load_balancer/fleet.py` (new `stage_from_tapis`, `publish_to_tapis`), `load_balancer/config.py` (Tapis base URL, system ID, base paths)
- Changed: `notebooks/rubric-fppg-deliverables-review.ipynb` (optional Corral source/destination cells)
- New tests under `tests/`; docs: `docs/architecture.md`, `docs/user-guide.md`, `docs/design/README.md`
- DSO-Architecture docs: add the new dependency on Tapis Files to the service page, per the global rule.

## API/schema changes

No new service API. Consumes existing Tapis Files endpoints (`/v3/files/content`, `/v3/files/ops`). New configuration values: Tapis base URL, Corral system ID, input and output base paths. New script contracts as described above.

## Data flow

```
Corral (Tapis system)  --HTTPS GET-->  each VM  (expand to scratch, run plans)
each VM (zip outputs)  --HTTPS POST->  Corral (Tapis system)
```

Control (start, poll, stop) still goes over WinRM/SSH; only bulk data moves to Tapis.

## Risks and tradeoffs

- **Token on the VM.** A JWT passed to eight VMs widens exposure. Mitigate with short lifetimes, a token scoped to the run's input and output paths where Tapis allows it, and no logging or disk persistence. The modeler-JWT versus service-account choice is open (below).
- **Token expiry mid-run.** A run longer than the token lifetime fails at publish time. Mitigate by requesting a fresh token for publish, or by minting a token whose lifetime covers the expected walltime (Path 2 already does this for the per-run credential).
- **Eight simultaneous downloads** of one large zip from Corral. Likely fine; measure on the first real run.
- **Large outputs.** Single-request upload size limits in Tapis are unknown; may need chunking or a Tapis transfer for very large outputs.
- **Two code paths** (SFTP and Tapis) to maintain. Kept deliberately small: only the transfer step differs.

## Alternatives considered

- **Register each VM as a Tapis system (SSH/SFTP) and let Tapis push.** No code on the VM, but needs a stored per-VM credential in Tapis, and the current login (password plus TACC token) fits that poorly.
- **Keep SFTP, use Corral only as the source of truth.** Smallest change, but the operator machine stays in the data path, which does not help Path 2.

## Test plan

- Unit tests: argument validation and quoting for the new scripts' parameters, `Fleet.stage_from_tapis` agreement checks (same root and file count across VMs), token never appearing in progress output or exceptions.
- Script tests with a local HTTP stub standing in for Tapis Files (download, expand, 401, 5xx retry, checksum mismatch).
- One real dry run: fetch a small package to one VM and publish a small output, before any full fleet run.

## Documentation plan

Update `docs/architecture.md` and `docs/user-guide.md` for the Corral workflow and required configuration; add this spec to `docs/design/README.md`; update the DSO-Architecture service page and `docs/dev/environment-variables.md` if new env vars are introduced.

## Rollout/rollback plan

Additive: SFTP/WinRM upload remains the default until the Tapis path has passed a single-VM dry run and then a full fleet run. Rollback is switching the notebook or config back to `Fleet.stage`; nothing else depends on the new scripts.

## Open questions

1. Input and output base paths on the `ls6` system, and whether Corral is mounted there. System ID `ls6` is decided.
2. ~~Identity~~ Decided 2026-11-09: the operator mints a JWT locally from their username and password.
3. Corral quota and retention for packages and outputs.
4. Can the token be passed by environment variable or stdin through both the WinRM and SSH sessions, or only as an argument?
5. Tapis Files upload size limits for large HEC-RAS output sets.

## Decisions

- 2026-11-09: VMs pull from and push to Tapis Files over HTTPS (option 1). Rejected: registering VMs as Tapis systems (credential model), and keeping the operator machine in the data path. Basis: the project owner confirmed the VMs have outbound HTTPS.

- 2026-11-09: Tapis system is `ls6`. The notebook mints the JWT locally with the Tapis password grant (`POST /v3/oauth2/tokens`) from the operator's username and password; only the JWT is sent to the VMs, with a TTL just above the expected run time. The password is read via `getpass`/env, used once, and never logged or sent. Untested against the `portals` tenant; the single-VM dry run confirms it, with a device/browser flow as fallback.

- 2026-11-09 (implementation deviations): `TapisFiles` settings and `mint_token` live in a new `load_balancer/tapis.py` instead of `config.py`, since `config.py` holds run configuration. The token is passed as a script argument on every session type (not stdin/env): over WinRM it travels inside the encrypted session and is not on a process command line; over SSH it would be visible on the VM's command line, which the short TTL accepts. Errors from the VMs have the token replaced with `<token>`.
- 2026-11-09: Unit tests pass (47). The PowerShell scripts could not be executed here (no PowerShell on this machine) and Tapis was not contacted, so they are untested until the single-VM dry run.

## User feedback / decisions

- 2026-11-09: User confirmed outbound HTTPS from the VMs and asked to proceed; Corral location is awaited from TACC. 
- 2026-11-09: User approved the spec. `ls6` is mounted with Corral; the input and output paths are still awaited.
