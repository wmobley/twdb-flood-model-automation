"""Tapis Files transfer settings and local token minting for the DYNAMO VMs."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

DEFAULT_BASE_URL = "https://portals.tapis.io"
DEFAULT_SYSTEM_ID = "ls6"


@dataclass(frozen=True)
class TapisFiles:
    """Where model packages and outputs live in Tapis Files."""

    system_id: str = DEFAULT_SYSTEM_ID
    base_url: str = DEFAULT_BASE_URL

    def params(self, path: str) -> dict[str, str]:
        return {"BaseUrl": self.base_url, "SystemId": self.system_id, "Path": path}


@dataclass(frozen=True)
class TapisToken:
    """A short-lived access token. ``repr`` never shows the secret."""

    access_token: str
    expires_at: float

    def __repr__(self) -> str:
        return f"TapisToken(expires_in={self.seconds_left():.0f}s)"

    def seconds_left(self) -> float:
        return self.expires_at - time.time()


def mint_token(username: str, password: str, base_url: str = DEFAULT_BASE_URL, timeout: float = 30) -> TapisToken:
    """Exchange a username and password for a Tapis JWT (password grant). Run this on the operator's machine only;
    the password is used for this one request and only the token is ever sent to a VM."""
    body = json.dumps({"username": username, "password": password, "grant_type": "password"}).encode()
    request = urllib.request.Request(f"{base_url.rstrip('/')}/v3/oauth2/tokens", data=body,
                                     headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.load(response)
        access = payload["result"]["access_token"]
        return TapisToken(access["access_token"], time.time() + float(access["expires_in"]))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Tapis refused the token request (HTTP {exc.code})") from None
    except (urllib.error.URLError, KeyError, ValueError) as exc:
        raise RuntimeError(f"Tapis token request failed: {type(exc).__name__}") from None
