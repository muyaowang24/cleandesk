"""Keep the copy-paste templates and integration files consistent with the package."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from cleandesk.scaffold import template

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"

pytestmark = pytest.mark.skipif(not TEMPLATES.is_dir(), reason="templates not in this checkout")


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_access_rules_match_what_init_writes() -> None:
    rules = template("access-rules.md", "restricted")
    assert read("templates/restricted-material.md") == rules
    bullets = rules.split("\n", 2)[2]
    assert bullets in read("templates/cursor/restricted-material.mdc")
    assert rules in read("templates/copilot/restricted-material.instructions.md")
    assert "alwaysApply: true" in read("templates/cursor/restricted-material.mdc")


def test_claude_settings_template() -> None:
    data = json.loads(read("templates/claude/settings.json"))
    assert "Read(/restricted/**)" in data["permissions"]["ask"]
    command = data["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
    assert command == "cleandesk guard"


def test_pre_commit_and_action_integrations() -> None:
    hooks = read(".pre-commit-hooks.yaml")
    for hook_id in ("cleandesk-check", "cleandesk-audit", "cleandesk-sync"):
        assert f"- id: {hook_id}" in hooks
    assert "id: cleandesk-check" in read("templates/pre-commit-config.yaml")
    action = read("action.yml")
    assert "cleandesk check $CLEANDESK_ARGS" in action
    assert "${{ inputs.terms }}" in action and "run: cleandesk" in action
    assert "muyaowang24/cleandesk@v" in read("templates/github/cleandesk.yml")
