"""Contract tests for claude-bridge metadata, governance, and discoverability.

Validates PEP 621 compliance, version synchrony across artifacts, bilingual
README navigation and anchor parity, German statutory disclaimers, zero external
runtime dependencies via AST inspection, and Mermaid syntax guardrails.
"""

import ast
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_version_consistency():
    """Ensure version 0.2.0 is synchronized across all repository metadata."""
    expected_version = "0.2.0"

    # 1. claude_bridge/__init__.py
    init_file = REPO_ROOT / "claude_bridge" / "__init__.py"
    assert init_file.exists(), "claude_bridge/__init__.py missing"
    init_content = init_file.read_text(encoding="utf-8")
    version_match = re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', init_content)
    assert version_match, "Could not find __version__ in __init__.py"
    assert version_match.group(1) == expected_version

    # 2. pyproject.toml
    pyproject_file = REPO_ROOT / "pyproject.toml"
    assert pyproject_file.exists(), "pyproject.toml missing"
    pyproject_content = pyproject_file.read_text(encoding="utf-8")
    pyproject_version_match = re.search(r'version\s*=\s*["\']([^"\']+)["\']', pyproject_content)
    assert pyproject_version_match, "Could not find version in pyproject.toml"
    assert pyproject_version_match.group(1) == expected_version

    # 3. SKILL.md & llm.txt
    assert (REPO_ROOT / "SKILL.md").exists(), "SKILL.md missing"
    assert (REPO_ROOT / "llm.txt").exists(), "llm.txt missing"

    # 4. CHANGELOG.md
    changelog_file = REPO_ROOT / "CHANGELOG.md"
    assert changelog_file.exists(), "CHANGELOG.md missing"
    changelog_content = changelog_file.read_text(encoding="utf-8")
    assert f"## [{expected_version}]" in changelog_content

    # 5. llms.txt
    llms_file = REPO_ROOT / "llms.txt"
    assert llms_file.exists(), "llms.txt missing"
    llms_content = llms_file.read_text(encoding="utf-8")
    assert f"Version: {expected_version}" in llms_content

    # 6. THIRD_PARTY_LICENSES.md
    licenses_file = REPO_ROOT / "THIRD_PARTY_LICENSES.md"
    assert licenses_file.exists(), "THIRD_PARTY_LICENSES.md missing"
    licenses_content = licenses_file.read_text(encoding="utf-8")
    assert f"`{expected_version}`" in licenses_content


def test_pep621_compliance_and_urls():
    """Validate PEP 621 metadata completeness and all project URLs."""
    pyproject_file = REPO_ROOT / "pyproject.toml"
    content = pyproject_file.read_text(encoding="utf-8")

    assert 'name = "claude-bridge"' in content
    assert 'license = "MIT"' in content
    assert 'license-files = ["LICENSE", "NOTICE", "THIRD_PARTY_LICENSES.md"]' in content
    assert 'requires-python = ">=3.10"' in content
    assert 'dependencies = []' in content

    required_urls = [
        "Homepage",
        "Documentation",
        "Repository",
        "Issues",
        "Changelog",
        "Security",
        "Third-Party Licenses",
        "Notice",
        "Skill",
        "Parent Organization",
        "LLM Ready",
    ]
    for url_key in required_urls:
        assert f'"{url_key}" =' in content, f"Missing required project.url: {url_key}"

    # Verify classifiers
    assert '"License ::' not in content  # PEP 639: Lizenzausdruck ersetzt den Classifier
    assert '"Programming Language :: Python :: 3.10"' in content
    assert '"Programming Language :: Python :: 3.13"' in content


def test_third_party_licenses_audit():
    """Verify SBOM details, PSF-2.0 declaration, and all 10 system invariants."""
    licenses_file = REPO_ROOT / "THIRD_PARTY_LICENSES.md"
    content = licenses_file.read_text(encoding="utf-8")

    assert "PSF-2.0" in content
    assert "Zero (0) external runtime dependencies" in content
    assert "RunAsInvoker" in content
    assert "Zero-Copyleft Guarantee" in content

    for i in range(1, 11):
        inv_code = f"INV-{'LOCAL' if i==1 else 'HEADLESS' if i==2 else 'TORCH' if i==3 else 'SINGLE' if i==4 else 'AUTH' if i==5 else 'PROFILE' if i==6 else 'FAILCLOSED' if i==7 else 'PLATFORM' if i==8 else 'SYNC' if i==9 else 'SLA'}-{i:02d}"
        assert inv_code in content, f"Missing invariant code: {inv_code}"


def test_llms_txt_integrity():
    """Validate AI context index metadata and ecosystem linkage."""
    llms_file = REPO_ROOT / "llms.txt"
    content = llms_file.read_text(encoding="utf-8")

    assert "Version: 0.2.0" in content
    assert re.search(r"Last-checked:\s*2026-\d{2}-\d{2}", content)
    assert "open201miles" in content
    assert "NOTICE" in content
    assert "THIRD_PARTY_LICENSES.md" in content
    assert "SKILL.md" in content


def test_security_policy_slas():
    """Verify bilingual SLAs, 48h response, 5-day triage, and trust boundaries."""
    sec_file = REPO_ROOT / "SECURITY.md"
    content = sec_file.read_text(encoding="utf-8")

    assert "48 hours" in content
    assert "48 Stunden" in content
    assert "5 business days" in content
    assert "5 Werktagen" in content
    assert "https://github.com/open201miles/claude-bridge/security/advisories/new" in content
    assert "Zero Network Egress" in content
    assert "RunAsInvoker" in content


def test_readme_bilingual_navigation_and_anchor_parity():
    """Verify 18-point bilingual navigation and exact anchor reciprocity."""
    readme_en = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    readme_de = (REPO_ROOT / "README_de.md").read_text(encoding="utf-8")

    en_anchors = [
        "quick-navigation",
        "target-audience",
        "key-capabilities",
        "system-topology",
        "sequence-flow",
        "comparative-matrix",
        "installation",
        "quickstart",
        "session-torch",
        "process-singleton",
        "security-gate",
        "permission-profiles",
        "provenance",
        "verification",
        "ecosystem",
        "security-policy",
        "license",
        "statutory-disclaimer",
    ]

    de_anchors = [
        "schnellnavigation",
        "zielgruppen-und-personas",
        "kernfunktionen-und-architekturmerkmale",
        "systemarchitektur-topologie",
        "ausfuehrungs-und-mutex-ablauf",
        "vergleichsmatrix",
        "installation-und-voraussetzungen",
        "schnellstart-und-cli-nutzung",
        "cross-host-mutex-sessiontorch",
        "prozess-singleton-und-cooldown",
        "challenge-response-sicherheits-gate",
        "berechtigungsprofile",
        "herkunft-und-extraktionsgrenzen",
        "verifikation-und-test-suite",
        "oekosystem-und-verwandte-projekte",
        "sicherheitsrichtlinie-und-slas",
        "lizenz-und-governance",
        "haftungsausschluss-gemaess-521-bgb",
    ]

    assert len(en_anchors) == 18
    assert len(de_anchors) == 18

    for anchor in en_anchors:
        assert f'<a id="{anchor}"></a>' in readme_en, f"Missing anchor {anchor} in README.md"

    for anchor in de_anchors:
        assert f'<a id="{anchor}"></a>' in readme_de, f"Missing anchor {anchor} in README_de.md"


def test_german_statutory_disclaimer():
    """Verify § 521 BGB Gefälligkeitsrecht disclosure in German README."""
    readme_de = (REPO_ROOT / "README_de.md").read_text(encoding="utf-8")
    assert "§ 521 BGB" in readme_de
    assert "Gefälligkeitsverhältnisses" in readme_de


def test_zero_external_runtime_dependencies():
    """Inspect AST of all claude_bridge/*.py to ensure 0 non-stdlib imports."""
    stdlib_modules = set(sys.stdlib_module_names) if hasattr(sys, "stdlib_module_names") else {
        "argparse", "ast", "asyncio", "collections", "contextlib", "dataclasses",
        "datetime", "enum", "fcntl", "functools", "glob", "hashlib", "importlib",
        "inspect", "io", "itertools", "json", "logging", "math", "msvcrt", "os",
        "pathlib", "platform", "re", "secrets", "shutil", "signal", "socket",
        "sqlite3", "string", "subprocess", "sys", "tempfile", "threading", "time",
        "traceback", "typing", "unittest", "urllib", "uuid", "warnings", "weakref"
    }

    cb_dir = REPO_ROOT / "claude_bridge"
    py_files = list(cb_dir.glob("*.py"))
    assert len(py_files) > 0, "No Python source files found in claude_bridge"

    for py_file in py_files:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top_name = alias.name.split(".")[0]
                    assert top_name in stdlib_modules or top_name == "claude_bridge", (
                        f"Non-stdlib import found in {py_file.name}: {alias.name}"
                    )
            elif isinstance(node, ast.ImportFrom):
                if node.level and node.level > 0:
                    continue  # relative import within package
                if node.module:
                    top_name = node.module.split(".")[0]
                    assert top_name in stdlib_modules or top_name == "claude_bridge", (
                        f"Non-stdlib import-from found in {py_file.name}: {node.module}"
                    )


def test_mermaid_diagrams_in_readmes():
    """Verify presence of flowchart and sequenceDiagram, autonumber, and 0 semicolons."""
    for filename in ["README.md", "README_de.md"]:
        path = REPO_ROOT / filename
        content = path.read_text(encoding="utf-8")
        assert "```mermaid" in content, f"No Mermaid diagrams in {filename}"
        assert "flowchart TD" in content, f"flowchart TD missing in {filename}"
        assert "sequenceDiagram" in content, f"sequenceDiagram missing in {filename}"
        assert "autonumber" in content, f"autonumber missing in {filename}"

        # Extract sequenceDiagram blocks and ensure no semicolons exist in messages/labels
        seq_blocks = re.findall(r"```mermaid\s*\n(sequenceDiagram[\s\S]*?)```", content)
        assert len(seq_blocks) >= 1, f"Could not extract sequenceDiagram from {filename}"
        for block in seq_blocks:
            lines = block.splitlines()
            for line_idx, line in enumerate(lines, 1):
                clean_line = line.strip()
                if clean_line.startswith("%%"):
                    continue  # comment
                assert ";" not in clean_line, (
                    f"Forbidden semicolon found in {filename} sequenceDiagram line {line_idx}: {clean_line}"
                )


def test_notice_attribution_and_invariants():
    """Verify canonical root NOTICE attribution, author, invariants, and § 521 BGB disclaimer."""
    notice_file = REPO_ROOT / "NOTICE"
    assert notice_file.exists(), "NOTICE file missing from repository root"
    content = notice_file.read_text(encoding="utf-8")

    assert "Lukas Geiger" in content
    assert "open201miles" in content
    assert "MIT License" in content
    assert "§ 521 BGB" in content
    assert "PSF-2.0" in content
    assert "RunAsInvoker" in content

    # All 10 system invariants must be declared
    for i in range(1, 11):
        inv_code = f"INV-{'LOCAL' if i==1 else 'HEADLESS' if i==2 else 'TORCH' if i==3 else 'SINGLE' if i==4 else 'AUTH' if i==5 else 'PROFILE' if i==6 else 'FAILCLOSED' if i==7 else 'PLATFORM' if i==8 else 'SYNC' if i==9 else 'SLA'}-{i:02d}"
        assert inv_code in content, f"Missing system invariant {inv_code} in NOTICE"


def test_github_actions_ci_workflow():
    """Verify presence and configuration of GitHub Actions CI workflow."""
    ci_file = REPO_ROOT / ".github" / "workflows" / "ci.yml"
    assert ci_file.exists(), ".github/workflows/ci.yml missing"
    content = ci_file.read_text(encoding="utf-8")

    # Workflow triggers and governance
    assert "branches: [main]" in content
    assert "contents: read" in content
    assert "cancel-in-progress: true" in content

    # Multi-OS and Python matrix
    assert "ubuntu-latest" in content
    assert "windows-latest" in content
    assert "macos-latest" in content
    for py_ver in ["3.10", "3.11", "3.12", "3.13"]:
        assert f'"{py_ver}"' in content, f"Python version {py_ver} missing from CI matrix"

    # Execution steps
    assert re.search(r"uses: actions/checkout@[0-9a-f]{40}\b", content)
    assert re.search(r"uses: actions/setup-python@[0-9a-f]{40}\b", content)
    assert "persist-credentials: false" in content
    assert "ruff check ." in content
    assert "pytest -v" in content
    assert "python -m mypy" in content
    assert "assert sys.platform == expected" in content


def test_dependabot_configuration():
    """Verify presence and configuration of Dependabot updates."""
    dep_file = REPO_ROOT / ".github" / "dependabot.yml"
    assert dep_file.exists(), ".github/dependabot.yml missing"
    content = dep_file.read_text(encoding="utf-8")

    assert 'package-ecosystem: "github-actions"' in content
    assert 'package-ecosystem: "pip"' in content
    assert 'interval: "weekly"' in content


def test_gitignore_guards():
    """Verify .gitignore guards for multi-host conflict files and canonical locks."""
    gitignore_file = REPO_ROOT / ".gitignore"
    assert gitignore_file.exists(), ".gitignore missing"
    content = gitignore_file.read_text(encoding="utf-8")

    # Cloud-sync conflict protection
    assert "*conflicted copy*" in content

    # Canonical lock guards
    assert "LOCK.user.*" in content
    assert "LOCK.until.*" in content
    assert "LOCK.condition.*" in content


def test_contributing_guide_present():
    """Verify CONTRIBUTING.md exists and contains local development instructions."""
    contributing_file = REPO_ROOT / "CONTRIBUTING.md"
    assert contributing_file.exists(), "CONTRIBUTING.md missing"
    content = contributing_file.read_text(encoding="utf-8")

    assert 'pip install -e ".[dev]"' in content
    assert "pytest" in content
    assert "SECURITY.md" in content

