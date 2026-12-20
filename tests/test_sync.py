from __future__ import annotations

import json

import pytest

from cleandesk.sync import (
    BEGIN,
    END,
    SyncError,
    apply_sync,
    claude_rule_paths,
    detect_targets,
    plan_sync,
    update_claude_settings,
    update_ignore_file,
)
from conftest import MakeTree, load

AGENTIGNORE = "# off-desk\nrestricted/\n*.pem\n/data/raw/\nsecrets/*.key\n!keep.pem\n"


def test_update_ignore_file_creates_replaces_and_keeps_user_lines() -> None:
    first = update_ignore_file(None, ["a/"])
    assert first == f"{BEGIN}\na/\n{END}\n"
    with_user = "node_modules/\n" + first + "my-own\n"
    second = update_ignore_file(with_user, ["b/"])
    assert second == f"node_modules/\n{BEGIN}\nb/\n{END}\nmy-own\n"
    appended = update_ignore_file("existing", ["c/"])
    assert appended == f"existing\n\n{BEGIN}\nc/\n{END}\n"


def test_claude_rule_paths(make_tree: MakeTree) -> None:
    root = make_tree({".agentignore": AGENTIGNORE, "secrets/a.key": "x", "notes": "x"})
    (root / "plaindir").mkdir()
    paths, skipped = claude_rule_paths(
        load(root), ["restricted/", "*.pem", "/data/raw/", "secrets/*.key", "plaindir", "!keep.pem"]
    )
    assert paths == ["restricted/**", "*.pem", "/data/raw/**", "/secrets/*.key", "plaindir/**"]
    assert skipped == ["!keep.pem"]


def test_update_claude_settings_merges_and_is_idempotent() -> None:
    existing = json.dumps({"permissions": {"allow": ["Bash(ls)"], "ask": ["Read(x)"]}}, indent=4)
    updated = update_claude_settings(existing, ["restricted/**"], "ask")
    data = json.loads(updated)
    assert data["permissions"]["allow"] == ["Bash(ls)"]
    assert data["permissions"]["ask"] == ["Read(x)", "Read(restricted/**)", "Edit(restricted/**)"]
    assert updated.splitlines()[1].startswith("    ")  # indentation kept
    assert update_claude_settings(updated, ["restricted/**"], "ask") == updated


def test_update_claude_settings_rejects_bad_json() -> None:
    with pytest.raises(SyncError, match="not valid JSON"):
        update_claude_settings("{oops", ["x"], "ask")
    with pytest.raises(SyncError, match="must be a list"):
        update_claude_settings('{"permissions": {"deny": "x"}}', ["x"], "deny")


def test_detect_targets(make_tree: MakeTree) -> None:
    root = make_tree({"CLAUDE.md": "x", ".cursor/rules/a.mdc": "x", ".geminiignore": ""})
    assert detect_targets(load(root)) == ["claude", "gemini", "cursor"]


def test_plan_and_apply_sync(make_tree: MakeTree) -> None:
    root = make_tree({".agentignore": AGENTIGNORE, "CLAUDE.md": "x", ".cursorignore": "build/\n"})
    project = load(root)
    plan = plan_sync(project)
    assert {c.path for c in plan.pending} == {".claude/settings.json", ".cursorignore"}
    assert plan.skipped_patterns == ["!keep.pem"]
    apply_sync(project, plan)
    cursor = (root / ".cursorignore").read_text(encoding="utf-8")
    assert cursor.startswith("build/\n") and "restricted/" in cursor and "!keep.pem" in cursor
    settings = json.loads((root / ".claude/settings.json").read_text(encoding="utf-8"))
    assert "Read(restricted/**)" in settings["permissions"]["ask"]
    assert plan_sync(load(root)).pending == []  # idempotent


def test_deny_mode_and_notes(make_tree: MakeTree) -> None:
    root = make_tree({".agentignore": "restricted/\n"})
    plan = plan_sync(load(root), ["claude", "copilot", "codex"], claude_mode="deny")
    settings = json.loads(plan.changes[0].new)
    assert settings["permissions"]["deny"] == ["Read(restricted/**)", "Edit(restricted/**)"]
    assert any("Content exclusion" in n for n in plan.notes)
    assert any(n.startswith("OpenAI Codex") for n in plan.notes)


def test_legacy_ignore_files_are_kept_in_step(make_tree: MakeTree) -> None:
    root = make_tree({".agentignore": "restricted/\n", ".codeiumignore": "old/\n"})
    plan = plan_sync(load(root), ["windsurf"])
    assert [c.path for c in plan.changes] == [".devinignore", ".codeiumignore"]
    assert plan.changes[1].new.startswith("old/\n")


def test_agents_without_ignore_files_get_notes(make_tree: MakeTree) -> None:
    root = make_tree({".agentignore": "restricted/\n"})
    plan = plan_sync(load(root), ["qwen", "kiro"])
    assert [c.path for c in plan.changes] == [".kiroignore"]
    assert any("reads .agentignore itself" in n for n in plan.notes)


def test_errors(make_tree: MakeTree) -> None:
    with pytest.raises(SyncError, match=r"no \.agentignore"):
        plan_sync(load(make_tree({"a": "x"})))
    with pytest.raises(SyncError, match="unknown target"):
        plan_sync(load(make_tree({".agentignore": "x/\n"}, name="p2")), ["nope"])
