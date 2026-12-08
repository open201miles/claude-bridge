"""claude-bridge: reusable primitives for driving the Claude Code CLI headlessly.

Extracted from BACH's Claude Bridge service (system/hub/_services/claude_bridge/),
generalized to be usable outside BACH: no dependency on BACH's SQLite schema,
task/memory tables, or persona system. See README.md for scope and provenance.
"""

from .cli_session import ClaudeCliSession, ChatResult
from .torch import SessionTorch
from .singleton import ProcessLock, RestartCooldown
from .security import SecurityChallenge
from .permissions import PermissionProfileStore

__version__ = "0.2.0"

__all__ = [
    "ClaudeCliSession",
    "ChatResult",
    "SessionTorch",
    "ProcessLock",
    "RestartCooldown",
    "SecurityChallenge",
    "PermissionProfileStore",
    "__version__",
]
