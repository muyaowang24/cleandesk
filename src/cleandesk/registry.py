"""What each AI coding agent loads automatically, and how each one excludes files.

Facts here come from each tool's documentation; docs/agents.md lists the sources. When a tool
changes, update this table and the reference page together.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from cleandesk import frontmatter

ALWAYS = "always"
CONDITIONAL = "conditional"
MANUAL = "manual"

Classifier = Callable[[str], str]


def always(_text: str) -> str:
    return ALWAYS


def claude_rule(text: str) -> str:
    """.claude/rules/*.md: always, unless ``paths`` front matter scopes the rule."""
    meta, _ = frontmatter.split(text)
    return CONDITIONAL if meta.get("paths") else ALWAYS


def cursor_rule(text: str) -> str:
    """.cursor/rules/*.mdc: always only with ``alwaysApply: true``."""
    meta, _ = frontmatter.split(text)
    if frontmatter.is_true(meta.get("alwaysApply")):
        return ALWAYS
    if meta.get("globs") or meta.get("description"):
        return CONDITIONAL
    return MANUAL


def copilot_instructions(text: str) -> str:
    """.github/instructions/*.instructions.md: ``applyTo`` globs; ``**`` means always."""
    meta, _ = frontmatter.split(text)
    apply_to = frontmatter.as_text(meta.get("applyTo")).replace(" ", "")
    if apply_to in ("**", "**/*", "*"):
        return ALWAYS
    return CONDITIONAL if apply_to else MANUAL


def windsurf_rule(text: str) -> str:
    """.windsurf/rules/*.md: ``trigger: always_on | model_decision | glob | manual``."""
    meta, _ = frontmatter.split(text)
    trigger = frontmatter.as_text(meta.get("trigger")).strip().lower()
    if trigger in ("always_on", "always"):
        return ALWAYS
    if trigger == "manual":
        return MANUAL
    return CONDITIONAL if trigger else ALWAYS


def kiro_steering(text: str) -> str:
    """.kiro/steering/*.md: ``inclusion: always`` (default) | ``fileMatch`` | ``manual``."""
    meta, _ = frontmatter.split(text)
    inclusion = frontmatter.as_text(meta.get("inclusion")).strip().lower()
    if inclusion in ("", "always"):
        return ALWAYS
    return MANUAL if inclusion == "manual" else CONDITIONAL


def always_apply_flag(text: str) -> str:
    """Rules with an ``alwaysApply`` flag that defaults to true."""
    meta, _ = frontmatter.split(text)
    value = meta.get("alwaysApply")
    if value is None or frontmatter.is_true(value):
        return ALWAYS
    return CONDITIONAL


@dataclass(frozen=True)
class Agent:
    id: str
    name: str
    ignore_file: str | None = None
    ignore_scope: str = ""
    markers: tuple[str, ...] = ()  # paths whose presence shows the agent is used here


@dataclass(frozen=True)
class Source:
    """A file (or glob) that an agent loads without being asked."""

    pattern: str
    agents: tuple[str, ...]
    classify: Classifier = always
    note: str = ""


AGENTS: dict[str, Agent] = {
    a.id: a
    for a in [
        Agent(
            "claude",
            "Claude Code",
            ignore_scope="permission rules in .claude/settings.json (Read/Edit ask or deny)",
            markers=("CLAUDE.md", ".claude", "CLAUDE.local.md"),
        ),
        Agent(
            "codex",
            "OpenAI Codex",
            ignore_scope="no ignore file; keep material out of the tree or use instructions",
            markers=(".codex",),
        ),
        Agent(
            "gemini",
            "Gemini CLI",
            ignore_file=".geminiignore",
            ignore_scope="Gemini CLI file tools and @-commands",
            markers=("GEMINI.md", ".gemini"),
        ),
        Agent(
            "copilot",
            "GitHub Copilot",
            ignore_scope="content exclusion is a repository or organization setting on GitHub",
            markers=(".github/copilot-instructions.md", ".github/instructions"),
        ),
        Agent(
            "cursor",
            "Cursor",
            ignore_file=".cursorignore",
            ignore_scope="indexing and AI features, best effort (not terminal or MCP)",
            markers=(".cursor", ".cursorrules", ".cursorignore"),
        ),
        Agent(
            "windsurf",
            "Windsurf",
            ignore_file=".codeiumignore",
            ignore_scope="indexing and Cascade file access",
            markers=(".windsurf", ".windsurfrules", ".codeiumignore"),
        ),
        Agent(
            "jetbrains",
            "JetBrains AI Assistant and Junie",
            ignore_file=".aiignore",
            ignore_scope="AI Assistant and Junie file access",
            markers=(".aiassistant", ".junie", ".aiignore"),
        ),
        Agent(
            "cline",
            "Cline",
            ignore_file=".clineignore",
            ignore_scope="Cline file tools",
            markers=(".clinerules", ".clineignore"),
        ),
        Agent(
            "roo",
            "Roo Code",
            ignore_file=".rooignore",
            ignore_scope="Roo Code file tools",
            markers=(".roo", ".roorules", ".rooignore"),
        ),
        Agent(
            "kilo",
            "Kilo Code",
            ignore_file=".kilocodeignore",
            ignore_scope="Kilo Code file tools",
            markers=(".kilocode", ".kilocodeignore"),
        ),
        Agent(
            "aider",
            "Aider",
            ignore_file=".aiderignore",
            ignore_scope="files Aider adds to its repository map",
            markers=(".aider.conf.yml", ".aiderignore"),
        ),
        Agent(
            "continue",
            "Continue",
            ignore_file=".continueignore",
            ignore_scope="indexing",
            markers=(".continue", ".continueignore"),
        ),
        Agent(
            "augment",
            "Augment Code",
            ignore_file=".augmentignore",
            ignore_scope="indexing",
            markers=(".augment", ".augment-guidelines", ".augmentignore"),
        ),
        Agent(
            "goose",
            "Goose",
            ignore_file=".gooseignore",
            ignore_scope="Goose developer tools",
            markers=(".goosehints", ".gooseignore"),
        ),
        Agent(
            "crush",
            "Crush",
            ignore_file=".crushignore",
            ignore_scope="Crush file tools",
            markers=("CRUSH.md", ".crushignore"),
        ),
        Agent("amazonq", "Amazon Q Developer", markers=(".amazonq",)),
        Agent("kiro", "Kiro", markers=(".kiro",)),
        Agent("opencode", "OpenCode", markers=("opencode.json", ".opencode")),
        Agent("amp", "Amp"),
        Agent("zed", "Zed", markers=(".rules", ".zed")),
        Agent("qwen", "Qwen Code", markers=("QWEN.md", ".qwen")),
        Agent("warp", "Warp", markers=("WARP.md",)),
    ]
}

# Project-level files loaded at the start of a session (paths relative to the project root).
PROJECT_SOURCES: list[Source] = [
    Source("CLAUDE.md", ("claude",)),
    Source(".claude/CLAUDE.md", ("claude",)),
    Source("CLAUDE.local.md", ("claude",), note="personal, should be gitignored"),
    Source(".claude/rules/**/*.md", ("claude",), claude_rule),
    Source(
        "AGENTS.md",
        ("codex", "cursor", "copilot", "windsurf", "jetbrains", "opencode", "amp", "zed", "warp"),
    ),
    Source("AGENTS.override.md", ("codex",)),
    Source("GEMINI.md", ("gemini",)),
    Source(".github/copilot-instructions.md", ("copilot",)),
    Source(".github/instructions/**/*.instructions.md", ("copilot",), copilot_instructions),
    Source(".cursor/rules/**/*.mdc", ("cursor",), cursor_rule),
    Source(".cursorrules", ("cursor",), note="legacy"),
    Source(".windsurf/rules/**/*.md", ("windsurf",), windsurf_rule),
    Source(".windsurfrules", ("windsurf",), note="legacy"),
    Source(".junie/guidelines.md", ("jetbrains",)),
    Source(".aiassistant/rules/**/*.md", ("jetbrains",)),
    Source(".clinerules", ("cline",)),
    Source(".clinerules/**/*.md", ("cline",)),
    Source(".roorules", ("roo",)),
    Source(".roo/rules/**/*", ("roo",)),
    Source(".kilocode/rules/**/*", ("kilo",)),
    Source(".continue/rules/**/*.md", ("continue",), always_apply_flag),
    Source(".augment/rules/**/*.md", ("augment",)),
    Source(".augment-guidelines", ("augment",), note="legacy"),
    Source(".amazonq/rules/**/*.md", ("amazonq",)),
    Source(".kiro/steering/**/*.md", ("kiro",), kiro_steering),
    Source(".goosehints", ("goose",)),
    Source("CRUSH.md", ("crush",)),
    Source("QWEN.md", ("qwen",)),
    Source("WARP.md", ("warp",)),
    Source(".rules", ("zed",)),
]

# Files in the user's home directory loaded in every project (``~`` is the home directory).
HOME_SOURCES: list[Source] = [
    Source("~/.claude/CLAUDE.md", ("claude",)),
    Source("~/.claude/rules/**/*.md", ("claude",), claude_rule),
    Source("~/.codex/AGENTS.md", ("codex",)),
    Source("~/.codex/AGENTS.override.md", ("codex",)),
    Source("~/.gemini/GEMINI.md", ("gemini",)),
    Source("~/.codeium/windsurf/memories/global_rules.md", ("windsurf",)),
    Source("~/.config/opencode/AGENTS.md", ("opencode",)),
    Source("~/.config/amp/AGENTS.md", ("amp",)),
    Source("~/.config/goose/.goosehints", ("goose",)),
    Source("~/.kiro/steering/**/*.md", ("kiro",), kiro_steering),
]

# Agents whose instruction files support ``@path`` imports, with the maximum import depth.
IMPORT_DEPTH: dict[str, int] = {"claude": 4, "gemini": 5}

# Claude Code reads AGENTS.md only when no CLAUDE.md or CLAUDE.local.md is in the hierarchy.
CLAUDE_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md")


def agent_name(agent_id: str) -> str:
    agent = AGENTS.get(agent_id)
    return agent.name if agent else agent_id


def ignore_targets() -> dict[str, Agent]:
    """Agents that read a gitignore-style ignore file in the project root."""
    return {a.id: a for a in AGENTS.values() if a.ignore_file}
