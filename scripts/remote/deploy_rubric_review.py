"""Install or update the rubric review notebook machine-wide on DYNAMO VMs over WinRM.

Copies scripts/windows/Install-RubricReview.ps1 (plus the workstation script and catalog it reuses) to each VM, runs it
detached as Administrator, and follows its log until it ends. Logins are sequential, one attempt each, and stop at the
first failure (shared-account lockout protection); the installs then run on all VMs at once.

    python scripts/remote/deploy_rubric_review.py --hosts dynamo04            # one VM first
    python scripts/remote/deploy_rubric_review.py                             # all eight
    python scripts/remote/deploy_rubric_review.py --ref feat/x --bundle x.bundle   # a ref not pushed yet

Credentials come from the git-ignored .env (``username``/``password``) or a hidden prompt; the VM hostnames come from
``DYNAMO_HOSTS`` in the same file.
"""

from __future__ import annotations

import argparse
import getpass
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))  # use the checkout when the package is not pip-installed

from load_balancer import Fleet, dynamo_hosts, load_env, short_name  # noqa: E402

DEPLOY_DIR = r"rubric-review\deploy"  # under the remote user's home
MAX_POLL_MISSES = 10  # consecutive failed status checks (e.g. read timeouts on a busy VM) before giving up
FILES = ["scripts/windows/Install-RubricReview.ps1", "scripts/windows/Install-ModelingWorkstation.ps1",
         "configs/windows/modeling-workstation.json"]

START = r"""
$deploy = Join-Path $HOME '{deploy}'
$log = Join-Path $deploy 'install.log'; $exit = Join-Path $deploy 'install.exit'
Remove-Item -LiteralPath $log, $exit -ErrorAction SilentlyContinue
$installArgs = '-Ref {ref}' + $(if ('{bundle}') {{ ' -Bundle "' + (Join-Path $deploy '{bundle}') + '"' }} else {{ '' }})
$wrapper = Join-Path $deploy 'run-install.ps1'
@"
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$deploy\scripts\windows\Install-RubricReview.ps1" $installArgs *> "$log"
Set-Content -LiteralPath "$exit" -Value `$LASTEXITCODE
"@ | Set-Content -LiteralPath $wrapper -Encoding UTF8
$p = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{{
    CommandLine = 'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "' + $wrapper + '"'; CurrentDirectory = $deploy }}
if ($p.ReturnValue -ne 0) {{ throw "Win32_Process.Create returned $($p.ReturnValue)" }}
$p.ProcessId
"""

POLL = r"""
$deploy = Join-Path $HOME '{deploy}'
$log = Join-Path $deploy 'install.log'; $exit = Join-Path $deploy 'install.exit'
$fs = $null; $text = ''
if (Test-Path -LiteralPath $log) {{
    $fs = [IO.File]::Open($log, 'Open', 'Read', 'ReadWrite'); $r = New-Object IO.StreamReader($fs); $text = $r.ReadToEnd(); $r.Close()
}}
[pscustomobject]@{{ done = (Test-Path -LiteralPath $exit); exit = $(if (Test-Path -LiteralPath $exit) {{ (Get-Content -LiteralPath $exit -Raw).Trim() }} else {{ $null }}); log = $text }} | ConvertTo-Json -Compress
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--hosts", nargs="*", help="short or full host names (default: every VM in DYNAMO_HOSTS in .env)")
    parser.add_argument("--ref", default="main", help="branch to install (default: main)")
    parser.add_argument("--bundle", type=Path, help="git bundle holding --ref, for a branch that is not pushed")
    parser.add_argument("--poll", type=float, default=30, help="seconds between log checks")
    args = parser.parse_args()

    env = load_env(REPO / ".env") if (REPO / ".env").exists() else {}
    try:
        configured = dynamo_hosts(env, required=not args.hosts)
    except ValueError as exc:
        parser.error(str(exc))
    by_short = {short_name(h): h for h in configured}
    hosts = [h if "." in h else by_short.get(h, "") for h in args.hosts] if args.hosts else configured
    if not all(hosts):
        parser.error("a short host name must match an entry of DYNAMO_HOSTS in .env; otherwise give the full hostname")
    user = env.get("username") or input(r"VM username (e.g. DOMAIN\account): ")
    password = env.get("password") or getpass.getpass(f"{user} password: ")
    lock = threading.Lock()
    t0 = time.monotonic()

    def say(message: str) -> None:
        with lock:
            print(f"[{time.monotonic() - t0:6.0f}s] {message}", flush=True)

    fleet = Fleet.connect_winrm(hosts, user, password, progress=say)
    try:
        with ThreadPoolExecutor(max_workers=len(fleet.hosts)) as pool:
            results = dict(zip(fleet.hosts, pool.map(lambda h: _install(fleet.sessions[h], h, args, say), fleet.hosts)))
    finally:
        fleet.close()
    print(json.dumps({short_name(h): r for h, r in results.items()}, indent=1))
    return 0 if all(r["exit"] == "0" for r in results.values()) else 1


def _install(session, host: str, args: argparse.Namespace, say) -> dict:
    name = short_name(host)
    try:
        session._ps("$d = Join-Path $HOME '%s'; foreach ($s in 'scripts\\windows', 'configs\\windows') "
                    "{ New-Item -ItemType Directory -Force -Path (Join-Path $d $s) | Out-Null }" % DEPLOY_DIR)
        for rel in FILES:
            session.upload(REPO / rel, DEPLOY_DIR.split("\\", 1)[1] + "\\" + rel.replace("/", "\\"))
        bundle = ""
        if args.bundle:
            bundle = args.bundle.name
            session.upload(args.bundle, DEPLOY_DIR.split("\\", 1)[1] + "\\" + bundle)
        pid = session._ps(START.format(deploy=DEPLOY_DIR, ref=args.ref, bundle=bundle)).strip()
        say(f"[{name}] install started (process {pid})")
        seen, misses = 0, 0
        while True:
            time.sleep(args.poll)
            try:
                state = json.loads(session._ps(POLL.format(deploy=DEPLOY_DIR)))
                misses = 0
            except Exception as exc:  # noqa: BLE001 - the poll is read-only and the install runs on regardless
                misses += 1
                if misses >= MAX_POLL_MISSES:
                    raise
                say(f"[{name}] status check failed ({misses} of {MAX_POLL_MISSES}), install continues: {str(exc)[:120]}")
                continue
            lines = [line for line in state["log"].splitlines() if line.strip()]
            for line in lines[seen:]:
                if line.startswith("[") or "error" in line.lower():
                    say(f"[{name}] {line.strip()[:160]}")
            seen = len(lines)
            if state["done"]:
                say(f"[{name}] install finished, exit {state['exit']}")
                return {"exit": state["exit"], "tail": lines[-6:]}
    except Exception as exc:  # noqa: BLE001 - reported per VM; the others carry on
        say(f"[{name}] FAILED: {str(exc)[:200]}")
        return {"exit": None, "tail": [str(exc)[:400]]}


if __name__ == "__main__":
    raise SystemExit(main())
