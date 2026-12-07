"""The DYNAMO Windows VM pool: host list (from ``.env``, never the repository) and a set of connected sessions that can stage one model package everywhere.

Sessions are anything with ``run_script``, ``upload`` and ``close`` (see ``winrm``, ``remote`` and ``local``). Logins are
sequential and single-attempt because every VM shares one domain account that locks after a few failures.
"""

from __future__ import annotations

import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Mapping

from .tapis import TapisFiles, TapisToken

def dynamo_hosts(env: Mapping[str, str] | None = None, required: bool = True) -> list[str]:
    """The DYNAMO VM hostnames: ``DYNAMO_HOSTS`` (full hostnames, comma- or space-separated) from ``env``, else the environment.

    ``env`` is a ``load_env`` result (keys lower-cased). The names are kept out of the repository; the DYNAMO
    administrator supplies them. With ``required`` (the default) an empty list raises ``ValueError``.
    """
    raw = (env or {}).get("dynamo_hosts") or os.environ.get("DYNAMO_HOSTS", "")
    hosts = [h for h in re.split(r"[\s,]+", raw) if h]
    if required and not hosts:
        raise ValueError("No DYNAMO VMs configured: set DYNAMO_HOSTS in .env to their full hostnames, comma-separated")
    return hosts


def short_name(host: str) -> str:
    return host.split(".")[0]


class Fleet:
    """A set of connected VM sessions (anything with ``run_script``, ``upload`` and ``close``), keyed by host name."""

    def __init__(self, sessions: dict[str, Any]):
        if not sessions:
            raise ValueError("Fleet needs at least one connected session")
        self.sessions = dict(sessions)

    @classmethod
    def connect_winrm(cls, hosts: list[str], username: str, password: str | None,
                      progress: Callable[[str], None] = print) -> "Fleet":
        """Log in to each host **in turn** with one attempt each.

        The first host must succeed before any other is tried: a wrong password tried on eight VMs is eight
        failed logins on the same domain account, which locks it. Later hosts that fail are skipped, not retried.
        """
        from .winrm import WinRMSession

        sessions: dict[str, Any] = {}
        for host in hosts:
            try:
                sessions[host] = WinRMSession(host, username, password).connect()
                progress(f"[{short_name(host)}] connected")
            except Exception as exc:  # noqa: BLE001 - we report and move on; never retry a login
                if not sessions:
                    raise RuntimeError(f"Login to {host} failed; not trying the other hosts (account lockout protection): {exc}") from exc
                progress(f"[{short_name(host)}] SKIPPED, could not connect: {str(exc)[:200]}")
        return cls(sessions)

    @property
    def hosts(self) -> list[str]:
        return list(self.sessions)

    @property
    def calls(self) -> dict[str, Call]:
        return {host: session.run_script for host, session in self.sessions.items()}

    def stage(self, local_zip: str | Path, dest: str, progress: Callable[[str], None] = print) -> str:
        """Upload the zip to every VM at once and extract it; returns the (identical) models root on the VMs.

        A VM whose upload or extraction fails is reported, closed and dropped from the fleet so the review runs on the
        rest; staging only raises when no VM succeeded or the survivors disagree on what they extracted.
        """
        local_zip = Path(local_zip)

        def one(host: str) -> dict:
            session = self.sessions[host]
            progress(f"[{short_name(host)}] uploading {local_zip.name} ({local_zip.stat().st_size / 1e6:.0f} MB)")
            started = time.monotonic()
            zip_on_vm = session.upload(local_zip, "models.zip")
            progress(f"[{short_name(host)}] upload done in {time.monotonic() - started:.0f}s; extracting")
            staged = session.run_script("stage_models.ps1", timeout=1800, Zip=zip_on_vm, Dest=dest)
            progress(f"[{short_name(host)}] extracted {staged['fileCount']} files to {staged['root']}")
            return staged

        return self._agreed_root(self._stage_on_every_vm(one, progress))

    def stage_from_tapis(self, tapis: TapisFiles, path: str, dest: str, token: TapisToken, sha256: str = "",
                         progress: Callable[[str], None] = print) -> str:
        """Every VM downloads ``path`` from Tapis Files and extracts it; returns the (identical) models root.

        The token (not the password) is the only credential sent to the VMs, and it is stripped from any error text.
        """
        def one(host: str) -> dict:
            progress(f"[{short_name(host)}] downloading {tapis.system_id}:{path}")
            started = time.monotonic()
            staged = self._run_redacted(host, token, "fetch_models.ps1", timeout=3600, Dest=dest, Token=token.access_token,
                                        Sha256=sha256, **tapis.params(path))
            progress(f"[{short_name(host)}] fetched and extracted {staged['fileCount']} files in {time.monotonic() - started:.0f}s")
            return staged

        return self._agreed_root(self._stage_on_every_vm(one, progress))

    def publish_to_tapis(self, tapis: TapisFiles, directory: str, source: str, token: TapisToken, name: str,
                         progress: Callable[[str], None] = print) -> dict[str, dict]:
        """Every VM zips ``source`` and uploads it as ``<directory>/<vm>-<name>``; returns each VM's result."""
        def one(host: str) -> dict:
            target = f"{directory.rstrip('/')}/{short_name(host)}-{name}"
            uploaded = self._run_redacted(host, token, "publish_outputs.ps1", timeout=3600, Source=source,
                                          Token=token.access_token, **tapis.params(target))
            progress(f"[{short_name(host)}] published {uploaded['bytes'] / 1e6:.0f} MB to {tapis.system_id}:{target}")
            return uploaded

        return self._on_every_vm(one)

    def _run_redacted(self, host: str, token: TapisToken, script: str, timeout: float, **params: str) -> dict:
        try:
            return self.sessions[host].run_script(script, timeout=timeout, **{k: v for k, v in params.items() if v != ""})
        except Exception as exc:  # noqa: BLE001 - re-raised with the secret removed
            raise RuntimeError(str(exc).replace(token.access_token, "<token>")) from None

    def _stage_on_every_vm(self, one: Callable[[str], dict], progress: Callable[[str], None]) -> dict[str, dict]:
        """Like ``_on_every_vm`` but a VM that fails is reported and dropped from ``sessions`` instead of raising."""
        failures: dict[str, str] = {}

        def guarded(host: str) -> dict | None:
            try:
                return one(host)
            except Exception as exc:  # noqa: BLE001 - reported; the other VMs carry on
                failures[host] = str(exc)[:200]
                progress(f"[{short_name(host)}] SKIPPED, staging failed: {failures[host]}")
                return None

        results = self._on_every_vm(guarded)
        for host in failures:
            try:
                self.sessions.pop(host).close()
            except Exception:  # noqa: BLE001 - a dead connection may refuse to close
                pass
        staged = {host: result for host, result in results.items() if result is not None}
        if not staged:
            raise RuntimeError("Staging failed on every VM: " + "; ".join(f"{short_name(h)}: {m}" for h, m in failures.items()))
        return staged

    def _on_every_vm(self, one: Callable[[str], dict]) -> dict[str, dict]:
        with ThreadPoolExecutor(max_workers=len(self.sessions)) as pool:
            return dict(zip(self.hosts, pool.map(one, self.hosts)))

    @staticmethod
    def _agreed_root(results: dict[str, dict]) -> str:
        roots = {r["root"] for r in results.values()}
        counts = {r["fileCount"] for r in results.values()}
        if len(roots) != 1:
            raise RuntimeError(f"The models were extracted to different paths on different VMs: {sorted(roots)}")
        if len(counts) != 1:
            raise RuntimeError(f"The VMs extracted different numbers of files: " + ", ".join(
                f"{short_name(h)}={r['fileCount']}" for h, r in results.items()))
        return roots.pop()

    def close(self) -> None:
        for session in self.sessions.values():
            session.close()
