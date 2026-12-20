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


RESTRICTED_ASK = {"ask": ["Read(restricted/**)", "Edit(restricted/**)"], "deny": []}


def test_update_claude_settings_merges_and_is_idempotent() -> None:
    existing = json.dumps({"permissions": {"allow": ["Bash(ls)"], "ask": ["Read(x)"]}}, indent=4)
    updated = update_claude_settings(existing, RESTRICTED_ASK)
    data = json.loads(updated)
    assert data["permissions"]["allow"] == ["Bash(ls)"]
    assert data["permissions"]["ask"] == ["Read(x)", "Read(restricted/**)", "Edit(restricted/**)"]
    assert "deny" not in data["permissions"]
    assert updated.splitlines()[1].startswith("    ")  # indentation kept
    assert update_claude_settings(updated, RESTRICTED_ASK) == updated


def test_stale_and_moved_rules_are_removed_but_user_rules_kept() -> None:
    first = update_claude_settings('{"permissions": {"ask": ["Read(mine)"]}}', RESTRICTED_ASK)
    previous = {"ask": RESTRICTED_ASK["ask"], "deny": []}
    moved = {"ask": [], "deny": ["Read(restricted/**)", "Edit(restricted/**)"]}
    data = json.loads(update_claude_settings(first, moved, previous))
    assert data["permissions"]["ask"] == ["Read(mine)"]
    assert data["permissions"]["deny"] == moved["deny"]
    gone = json.loads(update_claude_settings(first, {"ask": [], "deny": []}, previous))
    assert gone["permissions"]["ask"] == ["Read(mine)"]


def test_rules_the_user_wrote_are_never_removed(make_tree: MakeTree) -> None:
    user = {"permissions": {"deny": ["Read(restricted/**)", "Read(*.pem)"]}}
    root = make_tree(
        {".agentignore": "restricted/\n*.pem\n", ".claude/settings.json": json.dumps(user)}
    )
    for _ in range(2):
        apply_sync(load(root), plan_sync(load(root), ["claude"]))
    deny = json.loads((root / ".claude/settings.json").read_text())["permissions"]["deny"]
    assert "Read(restricted/**)" in deny and "Read(*.pem)" in deny
    (root / ".agentignore").write_text("restricted/\n", encoding="utf-8")
    apply_sync(load(root), plan_sync(load(root), ["claude"]))
    deny = json.loads((root / ".claude/settings.json").read_text())["permissions"]["deny"]
    assert deny == ["Read(restricted/**)", "Read(*.pem)"]


def test_damaged_markers_and_line_endings(make_tree: MakeTree) -> None:
    damaged = f"{BEGIN}\nrestricted/\nmy-own/\n"
    with pytest.raises(SyncError, match="damaged"):
        update_ignore_file(damaged, ["restricted/"], ".cursorignore")
    crlf = update_ignore_file("build/\r\n", ["restricted/"])
    assert crlf == f"build/\r\n\r\n{BEGIN}\r\nrestricted/\r\n{END}\r\n"
    root = make_tree({".agentignore": "\ufeffrestricted/\n", ".cursorignore": "build/\r\n"})
    apply_sync(load(root), plan_sync(load(root), ["cursor"]))
    data = (root / ".cursorignore").read_bytes()
    assert data.startswith(b"build/\r\n") and b"\xef\xbb\xbf" not in data
    assert plan_sync(load(root), ["cursor"]).pending == []


def test_update_claude_settings_rejects_bad_json() -> None:
    with pytest.raises(SyncError, match="not valid JSON"):
        update_claude_settings("{oops", RESTRICTED_ASK)
    with pytest.raises(SyncError, match="must be a list"):
        update_claude_settings('{"permissions": {"ask": "x"}}', RESTRICTED_ASK)


def test_detect_targets(make_tree: MakeTree) -> None:
    root = make_tree({"CLAUDE.md": "x", ".cursor/rules/a.mdc": "x", ".geminiignore": ""})
    assert detect_targets(load(root)) == ["claude", "gemini", "cursor"]


def test_plan_and_apply_sync(make_tree: MakeTree) -> None:
    root = make_tree({".agentignore": AGENTIGNORE, "CLAUDE.md": "x", ".cursorignore": "build/\n"})
    project = load(root)
    plan = plan_sync(project)
    assert {c.path for c in plan.pending} == {
        ".claude/settings.json",
        ".claude/cleandesk-rules.json",
        ".cursorignore",
    }
    assert plan.skipped_patterns == ["!keep.pem"]
    apply_sync(project, plan)
    cursor = (root / ".cursorignore").read_text(encoding="utf-8")
    assert cursor.startswith("build/\n") and "restricted/" in cursor and "!keep.pem" in cursor
    settings = json.loads((root / ".claude/settings.json").read_text(encoding="utf-8"))
    assert "Read(restricted/**)" in settings["permissions"]["ask"]
    assert "Read(*.pem)" in settings["permissions"]["deny"]  # secrets are always denied
    assert plan_sync(load(root)).pending == []  # idempotent

    (root / ".agentignore").write_text("*.pem\n", encoding="utf-8")
    apply_sync(load(root), plan_sync(load(root)))
    settings = json.loads((root / ".claude/settings.json").read_text(encoding="utf-8"))
    assert settings["permissions"]["ask"] == []
    assert settings["permissions"]["deny"] == ["Read(*.pem)", "Edit(*.pem)"]


def test_deny_mode_and_notes(make_tree: MakeTree) -> None:
    root = make_tree({".agentignore": "restricted/\n"})
    plan = plan_sync(load(root), ["claude", "copilot", "codex"], claude_mode="deny")
    settings = json.loads(plan.changes[0].new)
    assert settings["permissions"]["deny"] == ["Read(restricted/**)", "Edit(restricted/**)"]
    assert "ask" not in settings["permissions"]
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


def test_copilot_paths() -> None:
    from cleandesk.sync import copilot_paths

    lines = ["restricted/", "/data/raw/", "*.pem", "docs/secret.md", "!keep.pem"]
    assert copilot_paths(lines) == ["**/restricted/**", "/data/raw/**", "*.pem", "/docs/secret.md"]


def test_copilot_paths_for_existing_directories(make_tree: MakeTree) -> None:
    from cleandesk.sync import copilot_paths

    root = make_tree({"vault/a.md": "x"})
    assert copilot_paths(["/vault"], root) == ["/vault/**"]
