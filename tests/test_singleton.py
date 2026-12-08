import os
import time

from claude_bridge.singleton import ProcessLock, RestartCooldown


def test_acquire_and_release(tmp_path):
    lock = ProcessLock(tmp_path / "daemon.lock")
    assert lock.acquire() is True
    assert lock.running_pid() == os.getpid()
    lock.release()
    assert lock.running_pid() == 0


def test_second_acquire_in_same_process_object_is_reentrant_via_context(tmp_path):
    path = tmp_path / "daemon.lock"
    with ProcessLock(path) as lock:
        assert lock.running_pid() == os.getpid()
    # released after the with-block
    assert ProcessLock(path).running_pid() == 0


def test_running_pid_zero_when_no_lock_file(tmp_path):
    lock = ProcessLock(tmp_path / "missing.lock")
    assert lock.running_pid() == 0


def test_restart_cooldown_blocks_immediate_restart(tmp_path):
    cooldown = RestartCooldown(tmp_path / "last_start.txt", min_interval_seconds=60)
    assert cooldown.allowed() is True
    cooldown.record_start()
    assert cooldown.allowed() is False
    assert cooldown.remaining_seconds() > 0


def test_restart_cooldown_allows_after_interval(tmp_path):
    cooldown = RestartCooldown(tmp_path / "last_start.txt", min_interval_seconds=0.01)
    cooldown.record_start()
    time.sleep(0.02)
    assert cooldown.allowed() is True
