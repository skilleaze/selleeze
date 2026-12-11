"""Hosted mode (Selleeze on Railway): the dashboard answers to the named
public hostname over https, and nothing else changes. Off by default."""

import pytest
from starlette.testclient import TestClient

import selleeze.dashboard as dash
from selleeze import dashboard_auth as auth

HOST = "acme.selleeze.com"


@pytest.fixture
def env(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir()
    monkeypatch.setattr(dash, "ENV_FILE", tmp_path / ".env")
    monkeypatch.setattr(dash, "DB_PATH", tmp_path / "data" / "selleeze.db")
    dash.token_store.configure(tmp_path / "data" / "dashboard-token")
    return {"token": dash.token_store.get()}


def test_off_by_default(monkeypatch):
    monkeypatch.delenv(auth.PUBLIC_HOST_ENV, raising=False)
    assert auth.public_hosts() == frozenset()
    with pytest.raises(dash.DashboardSetupError):
        dash._check_loopback_bind("0.0.0.0")


@pytest.mark.parametrize("raw,expected", [
    ("acme.selleeze.com", {"acme.selleeze.com"}),
    (" https://Acme.Selleeze.com/ , x.up.railway.app", {"acme.selleeze.com", "x.up.railway.app"}),
    ("localhost,127.0.0.1", set()),           # loopback is never a public host
    ("evil.example@acme.selleeze.com", set()),  # malformed is dropped
    ("", set()),
])
def test_public_hosts_are_parsed_strictly(monkeypatch, raw, expected):
    monkeypatch.setenv(auth.PUBLIC_HOST_ENV, raw)
    assert auth.public_hosts() == frozenset(expected)


def test_named_host_over_https_needs_the_token(env, monkeypatch):
    monkeypatch.setenv(auth.PUBLIC_HOST_ENV, HOST)
    assert dash._check_loopback_bind("0.0.0.0") == "0.0.0.0"
    assert dash.dashboard_url("0.0.0.0", 8080) == f"https://{HOST}/#token={env['token']}"
    with TestClient(dash.app, base_url=f"https://{HOST}") as c:
        assert c.get("/").status_code == 200
        assert c.get("/api/companies").status_code == 401
        ok = c.get("/api/companies", headers={"Authorization": f"Bearer {env['token']}",
                                               "Origin": f"https://{HOST}"})
        assert ok.status_code != 401 and ok.status_code != 403
        # Plain-http origin for the public host is not its own origin.
        bad = c.get("/api/companies", headers={"Authorization": f"Bearer {env['token']}",
                                                "Origin": f"http://{HOST}"})
        assert bad.status_code == 403


def test_other_hosts_still_refused_in_hosted_mode(env, monkeypatch):
    monkeypatch.setenv(auth.PUBLIC_HOST_ENV, HOST)
    with TestClient(dash.app, base_url=f"https://{HOST}") as c:
        for host in ("evil.example", "acme.selleeze.com.evil.example", "x" + HOST):
            r = c.get("/api/companies", headers={"Host": host,
                                                  "Authorization": f"Bearer {env['token']}"})
            assert r.status_code == 400, host


def test_wrapped_oauth_token_is_joined():
    from selleeze import claude_runtime
    env = claude_runtime.runtime_env("/tmp", {"CLAUDE_CODE_OAUTH_TOKEN": " sk-ant-oat01-abc\ndef \r\n"})
    assert env["CLAUDE_CODE_OAUTH_TOKEN"] == "sk-ant-oat01-abcdef"
