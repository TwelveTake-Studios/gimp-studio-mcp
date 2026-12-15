from __future__ import annotations

import ast
import io
import json
import os
import threading
import time

import pytest

from gimp_mcp import cli, install
from gimp_mcp.bridge import launcher
from gimp_mcp.bridge import protocol as P
from gimp_mcp.bridge.client import BridgeClient, BridgeConnectionError, BridgeProtocolError
from gimp_mcp.server import GimpContext


# ---------------------------------------------------------------------------
# Bridge protocol version
# ---------------------------------------------------------------------------
def test_a_matching_protocol_connects(bridge_factory):
    srv = bridge_factory()
    client = BridgeClient(host=srv.host, port=srv.port, token=srv.token)
    client.connect()
    assert client.connected
    client.close()


@pytest.mark.parametrize("protocol, shown", [(P.PROTOCOL_VERSION + 1, str(P.PROTOCOL_VERSION + 1)),
                                             (None, "unknown")])
def test_a_different_protocol_is_refused_with_the_fix(bridge_factory, protocol, shown):
    srv = bridge_factory(protocol=protocol)
    client = BridgeClient(host=srv.host, port=srv.port, token=srv.token)
    with pytest.raises(BridgeProtocolError) as info:
        client.connect()
    assert not client.connected
    message = str(info.value)
    assert "protocol %s" % shown in message
    assert "gimp-mcp install-plugin --force" in message


def test_a_protocol_mismatch_reaches_the_caller_as_ok_false(bridge_factory, tmp_path, monkeypatch):
    srv = bridge_factory(protocol=P.PROTOCOL_VERSION + 1)
    endpoint = tmp_path / P.ENDPOINT_FILENAME
    endpoint.write_text(json.dumps({"host": srv.host, "port": srv.port, "token": srv.token,
                                    "pid": os.getpid()}), encoding="utf-8")
    monkeypatch.setenv(P.ENV_ENDPOINT, str(endpoint))
    ctx = GimpContext(prefer_headless=False)
    response = ctx.run("_result = 1")
    assert response.ok is False
    assert response.error.type == "BridgeProtocolError"
    assert "install-plugin --force" in response.error.message


# ---------------------------------------------------------------------------
# GIMP3_DIRECTORY
# ---------------------------------------------------------------------------
def test_a_relocated_gimp_profile_is_where_the_server_looks(tmp_path, monkeypatch):
    monkeypatch.delenv(P.ENV_ENDPOINT, raising=False)
    monkeypatch.setenv("GIMP3_DIRECTORY", str(tmp_path))
    assert P.gimp_user_dir() == str(tmp_path)
    assert P.default_endpoint_file() == os.path.join(str(tmp_path), P.ENDPOINT_FILENAME)
    assert install.resolve_gimp_dir() == str(tmp_path)


def test_an_explicit_endpoint_file_still_wins(tmp_path, monkeypatch):
    monkeypatch.setenv("GIMP3_DIRECTORY", str(tmp_path))
    monkeypatch.setenv(P.ENV_ENDPOINT, str(tmp_path / "elsewhere.json"))
    assert P.default_endpoint_file() == str(tmp_path / "elsewhere.json")


def test_without_gimp3_directory_the_standard_folders_are_used(tmp_path, monkeypatch):
    monkeypatch.delenv("GIMP3_DIRECTORY", raising=False)
    monkeypatch.setattr(P, "_gimp_config_base", lambda: str(tmp_path))
    (tmp_path / "3.2").mkdir()
    assert P.gimp_user_dir() == str(tmp_path / "3.2")


# ---------------------------------------------------------------------------
# doctor output
# ---------------------------------------------------------------------------
def _doctor_literals():
    tree = ast.parse(open(install.__file__, encoding="utf-8").read())
    doctor = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "doctor")
    return [n.value for n in ast.walk(doctor)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def test_doctor_text_is_plain_ascii():
    offenders = [s for s in _doctor_literals() if not s.isascii()]
    assert offenders == []


def test_doctor_runs_cleanly_with_nothing_installed(tmp_path, monkeypatch):
    monkeypatch.delenv(P.ENV_ENDPOINT, raising=False)
    monkeypatch.setenv("GIMP3_DIRECTORY", str(tmp_path))
    ok, lines = install.doctor()
    assert ok is False
    assert any("NOT INSTALLED - run" in line for line in lines)
    assert all(line.isascii() for line in lines if str(tmp_path) in line or "bridge" in line)


def test_doctor_printing_survives_a_console_that_cannot_show_a_character(monkeypatch):
    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
    monkeypatch.setattr("sys.stdout", stream)
    cli._emit("plug-ins dir : C:\\Users\\\u0161t\u011bp\u00e1n\\GIMP")
    stream.flush()
    text = raw.getvalue().decode("cp1252")
    assert "plug-ins dir" in text
    assert "\\u011b" in text


# ---------------------------------------------------------------------------
# Half-written endpoint files
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("content, complete", [
    (None, False),
    ("", False),
    ('{"host": "127.0.0.1", "po', False),
    ('{"host": "127.0.0.1", "port": 5}', False),
    ('{"host": "127.0.0.1", "port": 5, "token": "t"}', True),
])
def test_endpoint_complete(tmp_path, content, complete):
    path = tmp_path / "ep.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    assert launcher.endpoint_complete(str(path)) is complete


def test_the_client_waits_for_a_half_written_endpoint(tmp_path, bridge_factory):
    srv = bridge_factory()
    path = tmp_path / "ep.json"
    path.write_text('{"host": "127.0.0.1", "po', encoding="utf-8")

    def finish():
        time.sleep(0.3)
        path.write_text(json.dumps({"host": srv.host, "port": srv.port, "token": srv.token}),
                        encoding="utf-8")

    threading.Thread(target=finish, daemon=True).start()
    client = BridgeClient(endpoint_file=str(path), connect_timeout=3.0)
    client.connect()
    assert client.connected
    client.close()


def test_a_endpoint_that_never_completes_fails_within_the_connect_timeout(tmp_path):
    path = tmp_path / "ep.json"
    path.write_text('{"host": "127.0.0.1", "po', encoding="utf-8")
    client = BridgeClient(endpoint_file=str(path), connect_timeout=0.3)
    started = time.monotonic()
    with pytest.raises(BridgeConnectionError, match="could not read endpoint file"):
        client.connect()
    assert time.monotonic() - started < 2.0


class _SlowStartingGimp:
    def __init__(self, cmd, env=None, **_kw):
        self.endpoint = env[P.ENV_ENDPOINT]
        self.returncode = None
        with open(self.endpoint, "w", encoding="utf-8") as f:
            f.write('{"host": "127.0.0.1", "po')
        threading.Thread(target=self._finish, daemon=True).start()

    def _finish(self):
        time.sleep(0.4)
        with open(self.endpoint, "w", encoding="utf-8") as f:
            json.dump({"host": "127.0.0.1", "port": 1, "token": "t"}, f)

    def poll(self):
        return None

    def terminate(self):
        self.returncode = 1


def test_headless_start_waits_for_the_whole_endpoint_file(tmp_path, monkeypatch):
    seen = {}

    def connect(self):
        seen["info"] = P.read_endpoint_file(self.endpoint_file)

    monkeypatch.setattr(launcher, "find_gimp_console", lambda explicit=None: "gimp-console")
    monkeypatch.setattr(launcher.subprocess, "Popen", _SlowStartingGimp)
    monkeypatch.setattr(BridgeClient, "connect", connect)
    handle = launcher.launch_headless(endpoint_file=str(tmp_path / "ep.json"), wait=5.0)
    assert seen["info"]["token"] == "t"
    assert handle.endpoint_file == str(tmp_path / "ep.json")
