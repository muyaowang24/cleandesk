"""Consistency checks for the Claude Code plugin and marketplace in this repository."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from cleandesk import __version__, frontmatter

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "cleandesk"
GUARD_PLUGIN = ROOT / "plugins" / "cleandesk-guard"
# Manifest fields the Claude plugin directory accepts from unverified organizations (a subset).
DIRECTORY_FIELDS = {
    "name",
    "displayName",
    "version",
    "description",
    "author",
    "homepage",
    "repository",
    "documentationUrl",
    "supportUrl",
    "privacyPolicyUrl",
    "license",
    "keywords",
}
MAX_DESCRIPTION = 350  # skill descriptions load in every session: keep them short

pytestmark = pytest.mark.skipif(not PLUGIN.is_dir(), reason="plugin not in this checkout")


def load_json(path: Path) -> dict:  # type: ignore[type-arg]
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("plugin", [PLUGIN, GUARD_PLUGIN], ids=lambda p: p.name)
def test_manifest_and_marketplace_agree(plugin: Path) -> None:
    manifest = load_json(plugin / ".claude-plugin" / "plugin.json")
    market = load_json(ROOT / ".claude-plugin" / "marketplace.json")
    assert manifest["name"] == plugin.name
    assert manifest["version"] == __version__
    entry = next(p for p in market["plugins"] if p["name"] == manifest["name"])
    assert (ROOT / entry["source"]).resolve() == plugin.resolve()


def test_hook_points_at_the_bundled_guard() -> None:
    hooks = load_json(GUARD_PLUGIN / "hooks" / "hooks.json")["hooks"]["PreToolUse"]
    commands = [h["command"] for group in hooks for h in group["hooks"]]
    assert len(commands) == 1
    assert '"${CLAUDE_PLUGIN_ROOT}/hooks/guard.py"' in commands[0]
    assert "|| exit 0" in commands[0]  # no Python: stay out of the way instead of failing
    assert (GUARD_PLUGIN / "hooks" / "guard.py").is_file()


def test_skills_have_short_matching_front_matter() -> None:
    skills = sorted((PLUGIN / "skills").glob("*/SKILL.md"))
    assert {s.parent.name for s in skills} == {"audit", "migrate", "restricted-session"}
    for skill in skills:
        meta, body = frontmatter.split(skill.read_text(encoding="utf-8"))
        assert meta.get("name") == skill.parent.name
        description = frontmatter.as_text(meta.get("description"))
        assert 40 < len(description) <= MAX_DESCRIPTION, skill
        assert body.strip()


def test_skills_plugin_downloads_nothing() -> None:
    """The directory refuses set-up steps that download and run code without a pinned checksum."""
    pattern = re.compile(r"\b(?:uvx|pipx|npx|pip install|curl|wget)\b|git\+https", re.IGNORECASE)
    hits = [
        f"{path.relative_to(PLUGIN)}:{number}"
        for path in sorted(PLUGIN.rglob("*.md"))
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if pattern.search(line)
    ]
    assert not hits, hits


def test_skills_plugin_stays_eligible_for_the_directory() -> None:
    """The plugin directory takes hooks, scripts and extra fields only from verified publishers."""
    files = [
        p.relative_to(PLUGIN) for p in PLUGIN.rglob("*") if p.is_file() and p.name != ".DS_Store"
    ]
    assert files
    assert all(p.suffix in {".md", ".json", ".png"} for p in files), files
    assert not (PLUGIN / "hooks").exists()
    assert set(load_json(PLUGIN / ".claude-plugin" / "plugin.json")) <= DIRECTORY_FIELDS
