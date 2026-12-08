# SPDX-License-Identifier: MIT
"""
ClaudeCliSession -- headless, persistent driving of the Claude Code CLI.

This is the generalized core of BACH's Claude Bridge daemon
(``run_claude_chat`` in ``bridge_daemon.py``): send a prompt to ``claude -p``
over stdin (avoids the Windows 32K command-line limit), stream stdout/stderr
with an *inactivity* timeout instead of an absolute one (a long-running tool
call should not be killed just because it takes a while), decode robustly
(UTF-8 first, then a permissive fallback), and optionally continue an
existing session via ``--continue``.

No BACH dependency: the caller supplies the CLI path (or lets this module
auto-detect it), the working directory, and the prompt text. There is no
coupling to a specific database, task system, or persona/prompt-building
convention -- callers own their own prompt construction.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

RATE_LIMIT_MARKERS = ("rate limit", "overloaded", "529", "quota", "capacity")


@dataclass
class ChatResult:
    """Outcome of one ``ClaudeCliSession.run`` call."""

    ok: bool
    text: str
    exit_code: Optional[int] = None
    duration_seconds: float = 0.0
    timed_out: bool = False
    fell_back_to_model: Optional[str] = None
    stderr_tail: str = ""


def find_claude_cli(configured_path: str = "") -> Optional[str]:
    """Resolve a usable path to the ``claude`` executable.

    Mirrors BACH's ``_resolve_claude_cli_path``: prefer an already-configured
    path if it still resolves, otherwise probe common install locations
    (PATH, npm global install, WinGet package folder, ``~/.local/bin``).
    Returns ``None`` if nothing is found.
    """
    if configured_path:
        p = Path(configured_path)
        if p.exists() or shutil.which(configured_path):
            return configured_path

    candidates = [
        shutil.which("claude"),
        str(Path(os.environ.get("APPDATA", "")) / "npm" / "claude"),
        str(Path(os.environ.get("APPDATA", "")) / "npm" / "claude.cmd"),
        "/usr/local/bin/claude",
        str(Path.home() / ".local" / "bin" / "claude"),
    ]
    localappdata = os.environ.get("LOCALAPPDATA", "")
    if localappdata:
        candidates.extend(
            str(p)
            for p in Path(localappdata).glob(
                "Microsoft/WinGet/Packages/Anthropic.ClaudeCode*/**/claude.exe"
            )
        )

    for c in candidates:
        if c and (Path(c).exists() or shutil.which(c)):
            return c
    return None


def _decode(raw: bytes) -> str:
    """UTF-8 first, then a lossy fallback -- never raises on odd bytes."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("utf-8", errors="replace")


@dataclass
class ClaudeCliSession:
    """Drives one logical, optionally session-persistent conversation with
    the Claude Code CLI via ``claude -p``.

    Not thread-safe by itself; callers running concurrent chats should use
    one instance per logical conversation (matches BACH's one-session-per-day
    chat model plus separate sandboxed workers).
    """

    cli_path: str = field(default_factory=lambda: find_claude_cli() or "claude")
    cwd: str = "."
    model: str = "sonnet"
    max_turns: int = 0  # 0 = no --max-turns flag
    inactivity_timeout_seconds: float = 0.0  # 0 = wait indefinitely
    permission_mode: str = "restricted"  # "restricted" | "full"
    allowed_tools: str = "Read,Grep,Glob,Bash"
    on_log: Optional[Callable[[str, str], None]] = None  # (message, level)

    def _log(self, msg: str, level: str = "INFO") -> None:
        if self.on_log:
            self.on_log(msg, level)

    def _build_command(self, use_continue: bool, model: str) -> list:
        cmd = [self.cli_path, "-p", "--output-format", "text"]
        if self.max_turns > 0:
            cmd += ["--max-turns", str(self.max_turns)]
        if use_continue:
            cmd += ["--continue"]
        if self.permission_mode == "full":
            cmd += ["--dangerously-skip-permissions"]
        else:
            cmd += ["--allowedTools", self.allowed_tools]
        cmd += ["--model", model]
        return cmd

    def run(self, prompt: str, use_continue: bool = False) -> ChatResult:
        """Send ``prompt`` to Claude Code and return the collected reply.

        ``use_continue=True`` resumes the CLI's own persisted session
        (``--continue``); the caller is responsible for deciding whether a
        session is still considered active (e.g. day-boundary resets) --
        this class only wraps the subprocess mechanics.
        """
        cmd = self._build_command(use_continue, self.model)
        env = os.environ.copy()
        env.setdefault("PYTHONIOENCODING", "utf-8")
        creation_flags = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW

        mode_str = "CONTINUE" if use_continue else "NEW"
        self._log(f"CHAT START [{mode_str}]: {self.cli_path} -p --model {self.model}")
        start = time.time()

        try:
            proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                cwd=self.cwd,
                creationflags=creation_flags,
            )
        except FileNotFoundError:
            self._log(f"CHAT ERROR [{mode_str}]: CLI not found: {self.cli_path}", "ERROR")
            return ChatResult(ok=False, text="Claude CLI not found. Check the configured path.")

        if proc.poll() is not None:
            stderr_out = self._safe_read_stderr(proc)[:500]
            self._log(f"CHAT ERROR [{mode_str}]: process exited early (code={proc.returncode})", "ERROR")
            return ChatResult(ok=False, text=f"Claude exited immediately (code={proc.returncode}). {stderr_out}",
                               exit_code=proc.returncode, stderr_tail=stderr_out)

        try:
            proc.stdin.write(prompt.encode("utf-8"))
            proc.stdin.close()
        except BrokenPipeError:
            stderr_out = self._safe_read_stderr(proc)[:500]
            proc.wait()
            self._log(f"CHAT ERROR [{mode_str}]: broken pipe: {stderr_out}", "WARN")
            return ChatResult(ok=False, text=f"Broken pipe writing prompt. {stderr_out}", stderr_tail=stderr_out)

        stdout_chunks: list = []
        stderr_chunks: list = []
        last_activity = [time.time()]

        def read_stdout():
            for chunk in iter(lambda: proc.stdout.read(256), b""):
                stdout_chunks.append(chunk)
                last_activity[0] = time.time()
            proc.stdout.close()

        def read_stderr():
            for chunk in iter(lambda: proc.stderr.read(256), b""):
                stderr_chunks.append(chunk)
            proc.stderr.close()

        t_out = threading.Thread(target=read_stdout, daemon=True)
        t_err = threading.Thread(target=read_stderr, daemon=True)
        t_out.start()
        t_err.start()

        timed_out = False
        while proc.poll() is None:
            time.sleep(1)
            if self.inactivity_timeout_seconds > 0 and (
                time.time() - last_activity[0] > self.inactivity_timeout_seconds
            ):
                proc.terminate()
                timed_out = True
                break

        t_out.join(5)
        t_err.join(5)

        duration = time.time() - start

        if timed_out:
            self._log(f"CHAT TIMEOUT [{mode_str}]: >{self.inactivity_timeout_seconds}s inactivity", "ERROR")
            return ChatResult(ok=False, text="Timed out (no output for too long).",
                               duration_seconds=duration, timed_out=True)

        stdout_text = _decode(b"".join(stdout_chunks))
        stderr_text = _decode(b"".join(stderr_chunks))
        self._log(f"CHAT DONE [{mode_str}]: {duration:.1f}s, exit={proc.returncode}")

        if proc.returncode != 0:
            stderr_tail = stderr_text.strip()[:500] or "unknown error"
            self._log(f"CHAT ERROR [{mode_str}]: {stderr_tail}", "ERROR")
            if self.model != "sonnet" and any(kw in stderr_tail.lower() for kw in RATE_LIMIT_MARKERS):
                fallback = self.run_with_model(prompt, use_continue, model="sonnet")
                if fallback.ok:
                    fallback.fell_back_to_model = "sonnet"
                    return fallback
            return ChatResult(ok=False, text=f"Error: {stderr_tail}", exit_code=proc.returncode,
                               duration_seconds=duration, stderr_tail=stderr_tail)

        output = stdout_text.strip()
        if not output:
            stderr_tail = stderr_text.strip()
            if stderr_tail:
                return ChatResult(ok=False, text=f"Error: {stderr_tail[:200]}",
                                   duration_seconds=duration, stderr_tail=stderr_tail)
            return ChatResult(ok=True, text="(no response)", duration_seconds=duration)

        return ChatResult(ok=True, text=output, exit_code=0, duration_seconds=duration)

    def run_with_model(self, prompt: str, use_continue: bool, model: str) -> ChatResult:
        """Re-run ``run()`` transiently against a different model (used for
        the rate-limit fallback path) without mutating ``self.model``."""
        original = self.model
        self.model = model
        try:
            return self.run(prompt, use_continue=use_continue)
        finally:
            self.model = original

    @staticmethod
    def _safe_read_stderr(proc: subprocess.Popen) -> str:
        try:
            return _decode(proc.stderr.read()) if proc.stderr else ""
        except Exception:
            return ""
