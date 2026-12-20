from __future__ import annotations

import pytest

from cleandesk.scaffold import RULES_HEADING, ScaffoldError, apply_init, plan_init
from conftest import MakeTree, load


def test_init_creates_everything_and_is_idempotent(make_tree: MakeTree) -> None:
    root = make_tree({"README.md": "x"})
    project = load(root)
    apply_init(project, plan_init(project))
    for rel in (
        ".agentignore",
        "restricted/README.md",
        "restricted/sources.md",
        "restricted/terms.txt",
        ".gitignore",
        "AGENTS.md",
    ):
        assert (root / rel).is_file(), rel
    assert (root / "restricted/docs").is_dir()
    assert "restricted/" in (root / ".agentignore").read_text(encoding="utf-8")
    assert "restricted/terms.txt" in (root / ".gitignore").read_text(encoding="utf-8")
    assert RULES_HEADING in (root / "AGENTS.md").read_text(encoding="utf-8")

    again = plan_init(load(root))
    assert again.changes == []
    assert again.directories == []


def test_init_extends_existing_instruction_files(make_tree: MakeTree) -> None:
    root = make_tree({"CLAUDE.md": "# Mine\nKeep this.\n", "AGENTS.md": "# Shared\n"})
    project = load(root)
    apply_init(project, plan_init(project, directory="vault"))
    claude = (root / "CLAUDE.md").read_text(encoding="utf-8")
    assert claude.startswith("# Mine\nKeep this.\n\n## Restricted material")
    assert "`vault/`" in claude
    assert RULES_HEADING in (root / "AGENTS.md").read_text(encoding="utf-8")


def test_init_adds_directory_to_existing_agentignore(make_tree: MakeTree) -> None:
    root = make_tree({".agentignore": "secrets/\n"})
    project = load(root)
    plan = plan_init(project, instructions=["CLAUDE.md"])
    change = next(c for c in plan.changes if c.path == ".agentignore")
    assert change.new == "secrets/\n\n/restricted/\n"


def test_invalid_directory_name(make_tree: MakeTree) -> None:
    with pytest.raises(ScaffoldError):
        plan_init(load(make_tree({})), directory="../escape")


def test_section_goes_only_into_agents_md_when_claude_md_imports_it(make_tree: MakeTree) -> None:
    root = make_tree({"CLAUDE.md": "@AGENTS.md\n", "AGENTS.md": "# Shared\n"})
    project = load(root)
    apply_init(project, plan_init(project))
    assert (root / "CLAUDE.md").read_text(encoding="utf-8") == "@AGENTS.md\n"
    assert RULES_HEADING in (root / "AGENTS.md").read_text(encoding="utf-8")


def test_refuses_the_home_directory(make_tree: MakeTree, monkeypatch: pytest.MonkeyPatch) -> None:
    from cleandesk.project import ConfigError

    root = make_tree({})
    monkeypatch.setenv("HOME", str(root))
    monkeypatch.setenv("USERPROFILE", str(root))
    with pytest.raises(ConfigError, match="home directory"):
        plan_init(load(root))
