"""Prove that consumer mistakes are rejected, rather than erased to Any."""

import subprocess
import sys
from pathlib import Path


def test_public_typing_rejects_invalid_consumers(tmp_path):
    root = Path(__file__).resolve().parents[1]
    invalid = tmp_path / "invalid_consumer.py"
    invalid.write_text(
        "from pathlib import Path\n"
        "from claude_bridge.cli import main\n"
        "from claude_bridge.permissions import PermissionProfileStore\n"
        "store = PermissionProfileStore(Path('unused'), Path('unused'))\n"
        "main([123])\n"
        "store.save_profile('bad', {'allow': [123]})\n"
        "profiles: dict[str, str] = store.list_profiles()\n"
        "in_sync: bool = store.status()['in_sync']\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "mypy", "--config-file", str(root / "pyproject.toml"),
         "--no-incremental", str(invalid)],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    # Both argv and nested rule elements must remain str; profile maps and
    # nullable sync state must retain their concrete public return types.
    for line, code in ((5, "list-item"), (6, "list-item"),
                       (7, "assignment"), (8, "assignment")):
        assert f"invalid_consumer.py:{line}: error:" in result.stdout, result.stdout
        assert f"[{code}]" in result.stdout, result.stdout
    assert "Found 4 errors in 1 file" in result.stdout, result.stdout
