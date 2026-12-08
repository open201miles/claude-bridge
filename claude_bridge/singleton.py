# SPDX-License-Identifier: MIT
"""
ProcessLock / RestartCooldown -- run-only-once guard for a long-lived daemon.

Generalized from the file-lock singleton and restart-loop protection in
BACH's ``bridge_daemon.py``. Two independent, composable pieces:

- ``ProcessLock``: an OS-level exclusive file lock (msvcrt on Windows,
  fcntl elsewhere) holding the current PID, so a second instance can detect
  "someone is already running" reliably (a bare PID file can go stale after
  a crash; the OS lock cannot).
- ``RestartCooldown``: a minimum-interval guard against restart loops (e.g.
  a supervisor that keeps relaunching a daemon that keeps crashing).
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path


class ProcessLock:
    """Exclusive file lock used as a run-once guard.

    The OS-level lock (``lock_path``) and the human/diagnostic-readable PID
    are kept in two separate files on purpose: on Windows, ``msvcrt.locking``
    locks a *byte range*, and a second attempt to read that same range --
    even from a fresh handle in the *same* process -- raises
    ``PermissionError`` until the lock is released. Reading the PID back
    would therefore fail for as long as the lock is actually held, which is
    exactly when it needs to be readable. The PID instead lives in an
    unlocked sidecar file next to the lock.
    """

    def __init__(self, lock_path: Path):
        self.lock_path = Path(lock_path)
        self.pid_path = self.lock_path.with_name(self.lock_path.name + ".pid")
        self._handle = None

    def acquire(self) -> bool:
        """Try to become the sole holder. Returns False if another live
        process already holds the lock."""
        try:
            self.lock_path.parent.mkdir(parents=True, exist_ok=True)
            self._handle = open(self.lock_path, "a+")
            if sys.platform == "win32":
                import msvcrt

                self._handle.seek(0)
                msvcrt.locking(self._handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self._handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            # Lock acquired -- record the PID where it can still be read
            # back while the lock is held (see class docstring).
            self.pid_path.write_text(str(os.getpid()), encoding="utf-8")
            return True
        except (OSError, IOError):
            if self._handle:
                self._handle.close()
                self._handle = None
            return False

    def release(self) -> None:
        if self._handle:
            try:
                if sys.platform == "win32":
                    import msvcrt

                    self._handle.seek(0)
                    try:
                        msvcrt.locking(self._handle.fileno(), msvcrt.LK_UNLCK, 1)
                    except OSError:
                        pass
                else:
                    import fcntl

                    fcntl.flock(self._handle.fileno(), fcntl.LOCK_UN)
                self._handle.close()
            except Exception:
                pass
            self._handle = None
        try:
            self.lock_path.unlink(missing_ok=True)
        except Exception:
            pass
        try:
            self.pid_path.unlink(missing_ok=True)
        except Exception:
            pass

    def running_pid(self) -> int:
        """PID recorded by the current lock holder, but only if that
        process is actually still alive; 0 otherwise (stale or absent
        sidecar file -- e.g. after a crash that skipped ``release()``)."""
        if not self.pid_path.exists():
            return 0
        try:
            content = self.pid_path.read_text(encoding="utf-8").strip()
            if not content:
                return 0
            pid = int(content)
            return pid if _is_process_running(pid) else 0
        except Exception:
            return 0

    def __enter__(self) -> "ProcessLock":
        if not self.acquire():
            raise RuntimeError(f"Another process already holds the lock: {self.lock_path}")
        return self

    def __exit__(self, *exc) -> None:
        self.release()


def _is_process_running(pid: int) -> bool:
    if sys.platform == "win32":
        try:
            import ctypes

            handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
            if handle:
                ctypes.windll.kernel32.CloseHandle(handle)
                return True
            return False
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # exists, just not ours to signal


class RestartCooldown:
    """Refuses to allow a restart more often than every
    ``min_interval_seconds``, persisted in a small marker file so the
    cooldown survives across separate process invocations."""

    def __init__(self, marker_path: Path, min_interval_seconds: float = 30.0):
        self.marker_path = Path(marker_path)
        self.min_interval_seconds = min_interval_seconds

    def allowed(self) -> bool:
        try:
            if self.marker_path.exists():
                last = float(self.marker_path.read_text(encoding="utf-8").strip())
                if time.time() - last < self.min_interval_seconds:
                    return False
        except Exception:
            pass
        return True

    def remaining_seconds(self) -> float:
        try:
            if self.marker_path.exists():
                last = float(self.marker_path.read_text(encoding="utf-8").strip())
                return max(0.0, self.min_interval_seconds - (time.time() - last))
        except Exception:
            pass
        return 0.0

    def record_start(self) -> None:
        try:
            self.marker_path.parent.mkdir(parents=True, exist_ok=True)
            self.marker_path.write_text(str(time.time()), encoding="utf-8")
        except Exception:
            pass
