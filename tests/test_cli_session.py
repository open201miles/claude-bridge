"""Tests for ClaudeCliSession. Mocks subprocess.Popen entirely -- no real
``claude`` binary is required to run this suite."""

import io

import pytest

from claude_bridge import cli_session
from claude_bridge.cli_session import ChatResult, ClaudeCliSession, find_claude_cli


class _FakeStream(io.BytesIO):
    """BytesIO that survives .close() calls made by the code under test
    (so the test can still inspect nothing after the fact -- we just need
    read()/close() to not blow up)."""


class _FakePopen:
    """Stand-in for subprocess.Popen. First poll() call returns None
    (process still starting), every call after that returns ``returncode``
    -- matches the two poll() call sites in ClaudeCliSession.run()."""

    def __init__(self, cmd, stdin=None, stdout=None, stderr=None, env=None,
                 cwd=None, creationflags=0, *, returncode=0, stdout_bytes=b"",
                 stderr_bytes=b"", stdin_raises=None):
        self.cmd = cmd
        self.returncode = returncode
        self._poll_calls = 0
        self.stdout = _FakeStream(stdout_bytes)
        self.stderr = _FakeStream(stderr_bytes)
        self._stdin_raises = stdin_raises
        self.stdin = self  # write()/close() below double as stdin

    # -- stdin protocol --
    def write(self, data):
        if self._stdin_raises:
            raise self._stdin_raises

    def close(self):
        pass

    # -- process protocol --
    def poll(self):
        self._poll_calls += 1
        return None if self._poll_calls == 1 else self.returncode

    def terminate(self):
        self.returncode = -15

    def wait(self, timeout=None):
        return self.returncode


def _install_fake_popen(monkeypatch, **kwargs):
    def factory(cmd, **popen_kwargs):
        return _FakePopen(cmd, returncode=kwargs.get("returncode", 0),
                           stdout_bytes=kwargs.get("stdout_bytes", b""),
                           stderr_bytes=kwargs.get("stderr_bytes", b""),
                           stdin_raises=kwargs.get("stdin_raises"))

    monkeypatch.setattr(cli_session.subprocess, "Popen", factory)


def test_successful_run(monkeypatch):
    _install_fake_popen(monkeypatch, stdout_bytes="Hello from Claude".encode("utf-8"))
    session = ClaudeCliSession(cli_path="claude", cwd=".")
    result = session.run("hi")
    assert isinstance(result, ChatResult)
    assert result.ok is True
    assert result.text == "Hello from Claude"
    assert result.exit_code == 0


def test_nonzero_exit_returns_error(monkeypatch):
    _install_fake_popen(monkeypatch, returncode=1, stderr_bytes=b"boom")
    session = ClaudeCliSession(cli_path="claude", model="opus")
    result = session.run("hi")
    assert result.ok is False
    assert "boom" in result.text


def test_cli_not_found(monkeypatch):
    def factory(cmd, **kwargs):
        raise FileNotFoundError()

    monkeypatch.setattr(cli_session.subprocess, "Popen", factory)
    session = ClaudeCliSession(cli_path="does-not-exist")
    result = session.run("hi")
    assert result.ok is False
    assert "not found" in result.text.lower()


def test_broken_pipe_on_stdin_write(monkeypatch):
    _install_fake_popen(monkeypatch, stdin_raises=BrokenPipeError())
    session = ClaudeCliSession(cli_path="claude")
    result = session.run("hi")
    assert result.ok is False
    assert "pipe" in result.text.lower()


def test_rate_limit_triggers_model_fallback(monkeypatch):
    calls = {"n": 0}

    def factory(cmd, **kwargs):
        calls["n"] += 1
        if "opus" in cmd:
            # first call (opus) fails with a rate-limit-shaped stderr
            return _FakePopen(cmd, returncode=1, stderr_bytes=b"529 overloaded")
        # fallback call (sonnet) succeeds
        return _FakePopen(cmd, returncode=0, stdout_bytes=b"ok from sonnet")

    monkeypatch.setattr(cli_session.subprocess, "Popen", factory)
    session = ClaudeCliSession(cli_path="claude", model="opus")
    result = session.run("hi")
    assert result.ok is True
    assert result.fell_back_to_model == "sonnet"
    assert calls["n"] == 2


def test_empty_stdout_without_stderr_is_ok_but_empty(monkeypatch):
    _install_fake_popen(monkeypatch, returncode=0, stdout_bytes=b"")
    session = ClaudeCliSession(cli_path="claude")
    result = session.run("hi")
    assert result.ok is True
    assert result.text == "(no response)"


def test_find_claude_cli_prefers_configured_path(tmp_path):
    fake_cli = tmp_path / "claude.exe"
    fake_cli.write_text("stub")
    assert find_claude_cli(str(fake_cli)) == str(fake_cli)


def test_find_claude_cli_falls_back_to_none(monkeypatch):
    monkeypatch.setattr(cli_session.shutil, "which", lambda name: None)
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    assert find_claude_cli("/no/such/path") is None


@pytest.mark.parametrize("use_continue", [True, False])
def test_continue_flag_is_forwarded(monkeypatch, use_continue):
    seen_cmds = []

    def factory(cmd, **kwargs):
        seen_cmds.append(cmd)
        return _FakePopen(cmd, stdout_bytes=b"ok")

    monkeypatch.setattr(cli_session.subprocess, "Popen", factory)
    session = ClaudeCliSession(cli_path="claude")
    session.run("hi", use_continue=use_continue)
    assert ("--continue" in seen_cmds[0]) == use_continue
