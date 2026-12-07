"""load_balancer sessions and VM pool: WinRM quoting, sequential single-attempt logins, and staging agreement."""

import pytest

from load_balancer import Fleet, dynamo_hosts, short_name

HOSTS = ["dynamo", "dynamo02", "dynamo03"]


def test_hosts_list_comes_from_env_and_short_names(monkeypatch):
    monkeypatch.delenv("DYNAMO_HOSTS", raising=False)
    assert dynamo_hosts({"dynamo_hosts": "vm1.example.org, vm2.example.org vm3.example.org"}) == [
        "vm1.example.org", "vm2.example.org", "vm3.example.org"]
    assert dynamo_hosts({}, required=False) == []
    with pytest.raises(ValueError, match="DYNAMO_HOSTS"):
        dynamo_hosts({})
    monkeypatch.setenv("DYNAMO_HOSTS", "vm4.example.org")
    assert dynamo_hosts({}) == ["vm4.example.org"]  # the process environment when .env has no entry
    assert short_name("dynamo05.example.org") == "dynamo05" and short_name("dynamo") == "dynamo"


# ---- WinRM session --------------------------------------------------------------------------------------------

def test_winrm_run_script_quotes_parameters_and_parses_json(monkeypatch):
    from load_balancer.winrm import WinRMSession

    sent = []

    class FakeClient:
        def execute_ps(self, script):
            sent.append(script)
            return '{"ok": true}', type("S", (), {"error": []})(), False

    session = WinRMSession("h", "u", "p")
    session._client = FakeClient()
    assert session.run_script("inventory_ras.ps1", Root=r"C:\My Models\it's") == {"ok": True}
    assert sent[0].startswith("& {") and sent[0].rstrip().endswith(r"-Root 'C:\My Models\it''s'")
    with pytest.raises(ValueError):
        session.run_script("inventory_ras.ps1", Root='x"; calc')


def test_winrm_remote_errors_raise(monkeypatch):
    from load_balancer.winrm import WinRMSession

    class BadClient:
        def execute_ps(self, script):
            return "", type("S", (), {"error": ["boom"]})(), True

    session = WinRMSession("h", "u", "p")
    session._client = BadClient()
    with pytest.raises(RuntimeError, match="boom"):
        session.run_script("inventory_software.ps1")


def test_winrm_retries_once_on_a_transport_error_with_a_fresh_connection():
    pytest.importorskip("pypsrp")
    from pypsrp.exceptions import WinRMTransportError

    from load_balancer.winrm import WinRMSession

    class FlakyClient:
        def __init__(self, failures):
            self.failures, self.calls = failures, 0

        def execute_ps(self, script):
            self.calls += 1
            if self.failures:
                self.failures -= 1
                raise WinRMTransportError("http", 400, "")
            return '{"ok": true}', type("S", (), {"error": []})(), False

    session = WinRMSession("h", "u", "p")
    stale, fresh = FlakyClient(failures=1), FlakyClient(failures=0)
    session._client = stale
    session._new_client = lambda: fresh
    assert session.run_script("inventory_software.ps1") == {"ok": True}
    assert stale.calls == 1 and fresh.calls == 1 and session._client is fresh

    session._client = FlakyClient(failures=1)
    session._new_client = lambda: FlakyClient(failures=1)  # the fresh connection fails too: no second retry
    with pytest.raises(WinRMTransportError):
        session.run_script("inventory_software.ps1")


# ---- Fleet sessions --------------------------------------------------------------------------------------------

class FakeSession:
    def __init__(self, host, root=r"C:\Users\ACCOUNT\rubric-review\models", count=12, fail=False):
        self.host, self.root, self.count, self.fail, self.closed, self.uploaded = host, root, count, fail, False, []

    def connect(self):
        if self.fail:
            raise RuntimeError("login refused")
        return self

    def run_script(self, name, timeout=None, **params):
        assert name == "stage_models.ps1" and params["Zip"] == "rubric-review\\models.zip"
        return {"root": self.root, "fileCount": self.count}

    def upload(self, local, remote_name):
        self.uploaded.append((str(local), remote_name))
        return f"rubric-review\\{remote_name}"

    def close(self):
        self.closed = True


def test_stage_uploads_to_every_vm_and_checks_they_agree(tmp_path):
    zip_path = tmp_path / "models.zip"
    zip_path.write_bytes(b"zip")
    sessions = {h: FakeSession(h) for h in HOSTS}
    fleet = Fleet(sessions)
    assert fleet.stage(zip_path, "rubric-review\\models", progress=lambda m: None) == r"C:\Users\ACCOUNT\rubric-review\models"
    assert all(s.uploaded == [(str(zip_path), "models.zip")] for s in sessions.values())
    assert set(fleet.calls) == set(HOSTS)
    fleet.close()
    assert all(s.closed for s in sessions.values())

    sessions[HOSTS[2]].count = 11
    with pytest.raises(RuntimeError, match="different numbers of files"):
        Fleet(sessions).stage(zip_path, "rubric-review\\models", progress=lambda m: None)
    sessions[HOSTS[2]].count = 12
    sessions[HOSTS[2]].root = r"D:\elsewhere"
    with pytest.raises(RuntimeError, match="different paths"):
        Fleet(sessions).stage(zip_path, "rubric-review\\models", progress=lambda m: None)


def test_stage_drops_a_vm_whose_upload_fails_and_continues_on_the_rest(tmp_path):
    zip_path = tmp_path / "models.zip"
    zip_path.write_bytes(b"zip")
    sessions = {h: FakeSession(h) for h in HOSTS}

    def failing_upload(local, remote_name):
        raise RuntimeError("Bad HTTP response returned from the server. Code: 400")
    sessions[HOSTS[1]].upload = failing_upload
    fleet = Fleet(sessions)
    messages = []
    assert fleet.stage(zip_path, "rubric-review\\models", progress=messages.append) == r"C:\Users\ACCOUNT\rubric-review\models"
    assert fleet.hosts == [HOSTS[0], HOSTS[2]] and sessions[HOSTS[1]].closed
    assert any("SKIPPED" in m and "dynamo02" in m and "Code: 400" in m for m in messages)

    for s in sessions.values():
        s.upload = failing_upload
    with pytest.raises(RuntimeError, match="every VM"):
        Fleet(sessions).stage(zip_path, "rubric-review\\models", progress=lambda m: None)


def test_connect_stops_at_first_host_if_its_login_fails(monkeypatch):
    import load_balancer.fleet as fleet_mod

    attempts = []

    def fake_session(host, username, password):
        attempts.append(host)
        return FakeSession(host, fail=(host == HOSTS[0]))
    monkeypatch.setattr("load_balancer.winrm.WinRMSession", fake_session)
    with pytest.raises(RuntimeError, match="lockout"):
        fleet_mod.Fleet.connect_winrm(HOSTS, "u", "p", progress=lambda m: None)
    assert attempts == [HOSTS[0]]  # the other VMs were never tried


def test_connect_skips_a_later_host_that_fails(monkeypatch):
    import load_balancer.fleet as fleet_mod

    monkeypatch.setattr("load_balancer.winrm.WinRMSession", lambda host, u, p: FakeSession(host, fail=(host == HOSTS[1])))
    messages = []
    fleet = fleet_mod.Fleet.connect_winrm(HOSTS, "u", "p", progress=messages.append)
    assert fleet.hosts == [HOSTS[0], HOSTS[2]] and any("SKIPPED" in m for m in messages)
