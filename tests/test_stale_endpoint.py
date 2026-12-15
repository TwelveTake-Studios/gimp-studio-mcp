from __future__ import annotations

import os
import subprocess
import sys

import pytest

from gimp_mcp.bridge import launcher, protocol as P
from gimp_mcp.bridge.client import BridgeConnectionError, BridgeResponse
from gimp_mcp.server import GIMP_REPLACED, GimpContext


@pytest.fixture(scope="module")
def dead_pid() -> int:
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait()
    return proc.pid


def _write(path, **info):
    P.write_endpoint_file(str(path), {"host": "127.0.0.1", "port": 1, "token": "x", **info})
    return str(path)


def test_pid_alive_for_this_process():
    assert P.pid_alive(os.getpid()) is True


def test_pid_alive_for_an_exited_process(dead_pid):
    assert P.pid_alive(dead_pid) is False


@pytest.mark.parametrize("pid", [None, "", "abc", 0, -5])
def test_pid_alive_unknown_for_unusable_pids(pid):
    assert P.pid_alive(pid) is None


def test_endpoint_missing_is_not_live(tmp_path):
    assert P.endpoint_is_live(str(tmp_path / "none.json")) is False


def test_endpoint_with_a_dead_pid_is_not_live(tmp_path, dead_pid):
    assert P.endpoint_is_live(_write(tmp_path / "e.json", pid=dead_pid)) is False


def test_endpoint_with_a_running_pid_is_live(tmp_path):
    assert P.endpoint_is_live(_write(tmp_path / "e.json", pid=os.getpid())) is True


def test_endpoint_without_a_pid_is_live(tmp_path):
    assert P.endpoint_is_live(_write(tmp_path / "e.json")) is True


def test_unreadable_endpoint_is_live(tmp_path):
    path = tmp_path / "e.json"
    path.write_text("{not json", encoding="utf-8")
    assert P.endpoint_is_live(str(path)) is True


def test_user_dir_skips_a_dead_endpoint_in_an_older_release(monkeypatch, tmp_path, dead_pid):
    base = tmp_path / "GIMP"
    (base / "3.0").mkdir(parents=True)
    (base / "3.2").mkdir(parents=True)
    _write(base / "3.0" / P.ENDPOINT_FILENAME, pid=dead_pid)
    monkeypatch.setattr(P, "_gimp_config_base", lambda: str(base))
    monkeypatch.delenv(P.ENV_ENDPOINT, raising=False)
    assert os.path.basename(P.gimp_user_dir()) == "3.2"


def test_user_dir_prefers_a_live_endpoint_over_a_newer_dead_one(monkeypatch, tmp_path, dead_pid):
    base = tmp_path / "GIMP"
    (base / "3.0").mkdir(parents=True)
    (base / "3.2").mkdir(parents=True)
    live = _write(base / "3.0" / P.ENDPOINT_FILENAME, pid=os.getpid())
    dead = _write(base / "3.2" / P.ENDPOINT_FILENAME, pid=dead_pid)
    os.utime(live, (1_000_000, 1_000_000))
    os.utime(dead, (2_000_000, 2_000_000))
    monkeypatch.setattr(P, "_gimp_config_base", lambda: str(base))
    monkeypatch.delenv(P.ENV_ENDPOINT, raising=False)
    assert os.path.basename(P.gimp_user_dir()) == "3.0"


class FakeClient:
    def __init__(self, fail=False, session="s1"):
        self.fail = fail
        self.session = session
        self.endpoint_file = None
        self.closed = False

    def ensure_connected(self):
        if self.fail:
            raise BridgeConnectionError("cannot connect to bridge: refused")

    def info(self):
        return BridgeResponse(ok=True, result={"pid": 1})

    def close(self):
        self.closed = True


class FakeProc:
    def __init__(self, code=None):
        self.code = code

    def poll(self):
        return self.code


class FakeHeadless:
    def __init__(self, client, code=None, endpoint_file=None):
        self.client = client
        self.proc = FakeProc(code)
        self.endpoint_file = endpoint_file or os.path.join(os.path.dirname(__file__),
                                                           "no-such-endpoint.json")
        self.shut = False

    def shutdown(self):
        self.shut = True


@pytest.fixture
def no_env(monkeypatch):
    monkeypatch.delenv("GIMP_MCP_HEADLESS", raising=False)


def test_a_dead_endpoint_starts_headless(tmp_path, monkeypatch, dead_pid, no_env):
    monkeypatch.setenv(P.ENV_ENDPOINT, _write(tmp_path / "e.json", pid=dead_pid))
    started = []

    def fake_launch():
        started.append(1)
        return FakeHeadless(FakeClient())

    def no_attach():
        raise AssertionError("must not attach to a dead GIMP")

    monkeypatch.setattr(launcher, "launch_headless", fake_launch)
    monkeypatch.setattr(launcher, "attach_live", no_attach)
    response = GimpContext().call("info")
    assert response.ok
    assert started == [1]
    assert response.warnings == []


def test_a_live_gimp_that_closed_is_replaced_with_headless(tmp_path, monkeypatch, dead_pid, no_env):
    endpoint = _write(tmp_path / "e.json", pid=dead_pid)
    monkeypatch.setenv(P.ENV_ENDPOINT, endpoint)
    monkeypatch.setattr(launcher, "launch_headless", lambda: FakeHeadless(FakeClient(session="s2")))
    ctx = GimpContext()
    old = FakeClient(fail=True)
    ctx._client = old
    first = ctx.call("info")
    assert first.ok
    assert old.closed
    assert first.warnings == [GIMP_REPLACED]
    assert ctx.call("info").warnings == []


def test_a_live_gimp_still_running_but_refusing_is_an_error(tmp_path, monkeypatch, no_env):
    monkeypatch.setenv(P.ENV_ENDPOINT, _write(tmp_path / "e.json", pid=os.getpid()))

    def no_launch():
        raise AssertionError("must not start a second GIMP beside a running one")

    monkeypatch.setattr(launcher, "launch_headless", no_launch)
    ctx = GimpContext()
    ctx._client = FakeClient(fail=True)
    response = ctx.call("info")
    assert response.ok is False
    assert "gimp-mcp doctor" in response.error.message


def test_a_crashed_headless_gimp_is_relaunched(monkeypatch, no_env):
    fresh = FakeHeadless(FakeClient(session="s2"))
    monkeypatch.setattr(launcher, "launch_headless", lambda: fresh)
    ctx = GimpContext(prefer_headless=True)
    crashed = FakeHeadless(FakeClient(fail=True), code=1)
    ctx._headless = crashed
    ctx._client = crashed.client
    response = ctx.call("info")
    assert response.ok
    assert crashed.shut
    assert ctx._headless is fresh
    assert response.warnings == [GIMP_REPLACED]


def test_a_headless_gimp_whose_bridge_stopped_is_relaunched(tmp_path, monkeypatch, dead_pid,
                                                           no_env):
    fresh = FakeHeadless(FakeClient(session="s2"))
    monkeypatch.setattr(launcher, "launch_headless", lambda: fresh)
    ctx = GimpContext(prefer_headless=True)
    bridge_gone = FakeHeadless(FakeClient(fail=True), code=None,
                               endpoint_file=_write(tmp_path / "e.json", pid=dead_pid))
    ctx._headless = bridge_gone
    ctx._client = bridge_gone.client
    response = ctx.call("info")
    assert response.ok
    assert bridge_gone.shut
    assert response.warnings == [GIMP_REPLACED]


def test_a_running_headless_gimp_that_refuses_is_not_relaunched(tmp_path, monkeypatch, no_env):
    def no_launch():
        raise AssertionError("must not relaunch a running GIMP")

    monkeypatch.setattr(launcher, "launch_headless", no_launch)
    ctx = GimpContext(prefer_headless=True)
    running = FakeHeadless(FakeClient(fail=True), code=None,
                           endpoint_file=_write(tmp_path / "e.json", pid=os.getpid()))
    ctx._headless = running
    ctx._client = running.client
    assert ctx.call("info").ok is False
