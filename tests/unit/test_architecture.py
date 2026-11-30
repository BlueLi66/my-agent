import ast
from pathlib import Path

CORE_DIR = Path(__file__).resolve().parents[2] / "src" / "my_agent" / "core"

# AGENTS.md: core/ must not import concrete extensions, persistence implementations, or cli.
FORBIDDEN_PREFIXES = (
    "my_agent.cli",
    "my_agent.extensions",
    "my_agent.persistence",
    "my_agent.provider.anthropic",
    "my_agent.provider.fake",
)


def _imports(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.module


def test_core_does_not_import_outer_layers():
    violations = [
        f"{path.name}: {module}"
        for path in sorted(CORE_DIR.glob("*.py"))
        for module in _imports(path)
        if module.startswith(FORBIDDEN_PREFIXES)
    ]

    assert violations == []
