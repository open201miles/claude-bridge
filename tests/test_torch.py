from datetime import datetime, timedelta

from claude_bridge.torch import SessionTorch


def test_acquire_when_free(tmp_path):
    torch = SessionTorch(db_path=tmp_path / "torch.db")
    ok, msg = torch.acquire(holder="host-a")
    assert ok
    assert "acquired" in msg
    assert torch.current_holder() == "host-a"


def test_renew_by_same_holder(tmp_path):
    torch = SessionTorch(db_path=tmp_path / "torch.db")
    torch.acquire(holder="host-a")
    ok, msg = torch.acquire(holder="host-a")
    assert ok
    assert "renewed" in msg


def test_force_takeover_by_other_holder(tmp_path):
    torch = SessionTorch(db_path=tmp_path / "torch.db")
    torch.acquire(holder="host-a")
    ok, msg = torch.acquire(holder="host-b")
    assert ok
    assert "taken" in msg
    assert torch.current_holder() == "host-b"


def test_release_frees_the_torch(tmp_path):
    torch = SessionTorch(db_path=tmp_path / "torch.db")
    torch.acquire(holder="host-a")
    assert torch.release(holder="host-a") is True
    assert torch.current_holder() is None


def test_heartbeat_fails_after_takeover(tmp_path):
    torch = SessionTorch(db_path=tmp_path / "torch.db")
    torch.acquire(holder="host-a")
    torch.acquire(holder="host-b")
    assert torch.heartbeat(holder="host-a") is False
    assert torch.heartbeat(holder="host-b") is True


def test_is_mine(tmp_path):
    torch = SessionTorch(db_path=tmp_path / "torch.db")
    torch.acquire(holder="host-a")
    assert torch.is_mine(holder="host-a") is True
    assert torch.is_mine(holder="host-b") is False


def test_expired_holder_counts_as_free(tmp_path):
    torch = SessionTorch(db_path=tmp_path / "torch.db", timeout_seconds=0)
    torch.acquire(holder="host-a")
    # timeout_seconds=0 -> any elapsed time counts as expired
    import time

    time.sleep(0.01)
    assert torch.current_holder() is None


def test_is_mine_uses_the_same_expiry_boundary_as_current_holder(tmp_path):
    torch = SessionTorch(db_path=tmp_path / "torch.db", timeout_seconds=30)
    torch.acquire(holder="host-a")

    assert torch.current_holder() == "host-a"
    assert torch.is_mine(holder="host-a") is True

    expired_at = (datetime.now() - timedelta(seconds=31)).isoformat()
    conn = torch._conn()
    conn.execute(
        "UPDATE session_torch SET heartbeat_at = ? WHERE session_type = ?",
        (expired_at, torch.session_type),
    )
    conn.commit()
    conn.close()

    assert torch.current_holder() is None
    assert torch.is_mine(holder="host-a") is False
