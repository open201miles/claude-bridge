# Contributing to claude-bridge

Thank you for helping improve `claude-bridge`. The project is intentionally a
small, BACH-independent Python library, so changes should preserve that narrow
scope and remain usable without BACH data, services, or configuration.

## Local setup

Python 3.10 or newer is required. From the repository root, install the
development extra defined in `pyproject.toml`:

```bash
python -m pip install -e ".[dev]"
```

## Change workflow

1. Work on a focused local branch and keep unrelated changes out of the commit.
2. Add or update isolated tests for behavior changes.
3. Do not make tests launch a real Claude CLI or read or modify user settings.
   Use temporary paths and mocks for subprocess, torch, security, and permission
   profile behavior.
4. Run the verification commands below before submitting a change through the
   repository's existing review process.

```bash
python -m compileall -q claude_bridge tests
python -m ruff check .
python -m mypy
python -m pytest -q
```

The project has no runtime dependencies. Do not add BACH coupling or a new
dependency without documenting why the standard library is insufficient.

## CI and typing baseline

The existing `CI` workflow tests Python 3.10–3.13 on Windows, macOS and
Linux (12 jobs). Python 3.13 remains covered because it is already a published
classifier. Each job verifies the actual `sys.platform` against its matrix
entry before compilation, lint, pytest and mypy. A runner redirected to a
different OS must fail this check. The workflow uses pinned official actions,
read-only repository permission and no persisted checkout credentials.
Account billing/runner availability failures need a new authorized run after
the external blocker is resolved; local tests do not establish CI success.
Until a successful new run is read back, the READMEs link to the workflow
history without a green CI badge. Add the actual `ci.yml` status badge only
after that verification; keep its branch/ref and status truthful.

`.[dev]` includes **mypy 1.18.2**, pinned for a reproducible baseline targeting
Python 3.10 syntax/types. `python -m mypy` checks these explicit roots in
strict mode, with unreachable-code warnings:

- `claude_bridge/cli.py`, including `main(Sequence[str] | None) -> int`;
- `claude_bridge/permissions.py`, including every public store method;
- `tests/typing/public_api.py`, a static-only consumer contract.

Imported modules are analyzed for their signatures with `follow_imports =
"silent"`; diagnostics inside their bodies are outside this bounded baseline.
Their types remain available to the checked modules. This is **not a claim of
strict typing for the entire library**. There are no `ignore_errors`, blanket
`type: ignore` directives or `Any` replacements in this baseline.
The pytest negative consumer check proves invalid argv/rule elements, profile
map values and nullable sync results are rejected by the configured checker.

`PermissionProfile` describes optional `description: str`, `allow: list[str]`
and `deny: list[str]` fields; omitted lists behave as empty lists.
`PermissionStatus` specifies all returned fields, including `in_sync: bool |
None`. Both are ordinary dictionaries at runtime. JSON input remains an
existing trust boundary: casts at file reads describe the known schema
fragment without introducing validation, deleting extension keys or changing
existing malformed-input behavior. The settings permissions fragment and its
backup retain unknown fields. Casts after dictionary copies retain the same
schema; the dynamic argparse callback cast describes the registered handlers.
Rule-key casts describe the documented `allow`/`deny` lists while preserving
the existing `str` parameter and missing-rule behavior. No provider SDK or
runtime dependency is introduced.

Ruff is pinned to **0.15.18**, the version recorded in the successful existing
main-run lint step (run 38257141595, job 114838008385). Its rule configuration
and whole-repository scope are preserved. Newer unbounded Ruff defaults expand
the rule set; upgrading that baseline is a separate reviewed change.

## Security reports

Do not include credentials, session databases, or private configuration in a
public issue. Follow [SECURITY.md](SECURITY.md) for the current private-reporting
boundary; this guide does not establish a separate contact or disclosure
channel.

## Documentation

Keep [README.md](README.md) and [README_de.md](README_de.md) aligned when a
user-facing command, safety boundary, or navigation link changes. German text
must use UTF-8 and real umlauts.
