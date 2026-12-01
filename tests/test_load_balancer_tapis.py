"""Tapis Files transfer: token minting, fleet staging/publishing agreement, and the token never leaking."""

import io
import json
import time
import urllib.error

import pytest

from load_balancer import Fleet, TapisFiles, TapisToken, mint_token
from load_balancer.scripts import check_arg, read_script

TOKEN = TapisToken("eyJhbGciOi.payload.sig", time.time() + 3600)
TAPIS = TapisFiles()


class FakeSession:
    def __init__(self, result=None, error=None):
        self.result, self.error, self.calls = result, error, []

    def run_script(self, name, timeout=120, **params):
        self.calls.append((name, params))
        if self.error:
            raise self.error
        return self.result

    def close(self):
        pass


def fleet(**sessions):
    return Fleet({f"{name}.tacc.utexas.edu": s for name, s in sessions.items()})


def test_scripts_are_packaged_and_never_echo_the_token():
    for name in ("fetch_models.ps1", "publish_outputs.ps1"):
        text = read_script(name)
        assert "X-Tapis-Token" in text and "Write-Host $Token" not in text and "Write-Output $Token" not in text


def test_jwt_passes_the_argument_guard():
    assert check_arg(TOKEN.access_token) == TOKEN.access_token


def test_token_repr_hides_secret():
    assert TOKEN.access_token not in repr(TOKEN)


def test_stage_from_tapis_sends_params_and_returns_common_root():
    ok = {"root": r"C:\m", "fileCount": 5}
    a, b = FakeSession(ok), FakeSession(ok)
    root = fleet(dynamo=a, dynamo02=b).stage_from_tapis(TAPIS, "in/models.zip", r"C:\m", TOKEN, progress=lambda _m: None)
    assert root == r"C:\m"
    name, params = a.calls[0]
    assert name == "fetch_models.ps1"
    assert params["SystemId"] == "ls6" and params["Path"] == "in/models.zip" and params["Token"] == TOKEN.access_token
    assert "Sha256" not in params  # empty checksum is not sent


def test_stage_from_tapis_detects_disagreement():
    a, b = FakeSession({"root": r"C:\m", "fileCount": 5}), FakeSession({"root": r"C:\m", "fileCount": 4})
    with pytest.raises(RuntimeError, match="different numbers of files"):
        fleet(dynamo=a, dynamo02=b).stage_from_tapis(TAPIS, "p.zip", r"C:\m", TOKEN, progress=lambda _m: None)


def test_errors_never_contain_the_token():
    bad = FakeSession(error=RuntimeError(f"fetch_models.ps1 exited 1: bad -Token {TOKEN.access_token}"))
    with pytest.raises(RuntimeError) as err:
        fleet(dynamo=bad).stage_from_tapis(TAPIS, "p.zip", r"C:\m", TOKEN, progress=lambda _m: None)
    assert TOKEN.access_token not in str(err.value) and "<token>" in str(err.value)


def test_publish_names_output_per_vm():
    a, b = FakeSession({"path": "x", "bytes": 10}), FakeSession({"path": "x", "bytes": 20})
    out = fleet(dynamo=a, dynamo02=b).publish_to_tapis(TAPIS, "out/run1/", "results", TOKEN, "outputs.zip", progress=lambda _m: None)
    assert a.calls[0][1]["Path"] == "out/run1/dynamo-outputs.zip" and b.calls[0][1]["Path"] == "out/run1/dynamo02-outputs.zip"
    assert set(out) == {"dynamo.tacc.utexas.edu", "dynamo02.tacc.utexas.edu"}


def test_mint_token_parses_response(monkeypatch):
    body = json.dumps({"result": {"access_token": {"access_token": "abc.def.ghi", "expires_in": 14400}}}).encode()
    seen = {}

    def fake_urlopen(request, timeout):
        seen["url"], seen["body"] = request.full_url, json.loads(request.data)
        return io.BytesIO(body)

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    token = mint_token("u", "pw")
    assert seen["url"] == "https://portals.tapis.io/v3/oauth2/tokens" and seen["body"]["grant_type"] == "password"
    assert token.access_token == "abc.def.ghi" and 14000 < token.seconds_left() <= 14400


def test_mint_token_failure_does_not_leak_password(monkeypatch):
    def refuse(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 401, "no", {}, None)

    monkeypatch.setattr("urllib.request.urlopen", refuse)
    with pytest.raises(RuntimeError, match="HTTP 401") as err:
        mint_token("u", "s3cret-pw")
    assert "s3cret-pw" not in str(err.value)
