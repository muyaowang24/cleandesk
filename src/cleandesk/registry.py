"""What each AI coding agent loads automatically, and how each one keeps files out.

Facts come from each tool's documentation (and source code where the docs are thin), checked in
December 2026; docs/agents.md lists the sources. Agents change quickly: when one does, update this
module, docs/agents.md and the tests together.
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


def paths_rule(text: str) -> str:
    """Rules scoped by ``paths`` front matter (Claude Code, Cline): always unless scoped."""
    meta, _ = frontmatter.split(text)
    return CONDITIONAL if meta.get("paths") else ALWAYS


def cursor_rule(text: str) -> str:
    """Cursor and Trae ``.mdc`` rules: always only with ``alwaysApply: true``."""
    meta, _ = frontmatter.split(text)
    if frontmatter.is_true(meta.get("alwaysApply")):
        return ALWAYS
    if meta.get("globs") or meta.get("description"):
        return CONDITIONAL
    return MANUAL


def copilot_instructions(text: str) -> str:
    """``.github/instructions/*.instructions.md``: ``applyTo`` globs; ``**`` means always."""
    meta, _ = frontmatter.split(text)
    apply_to = frontmatter.as_text(meta.get("applyTo")).replace(" ", "")
    if apply_to in ("**", "**/*", "*"):
        return ALWAYS
    return CONDITIONAL if apply_to else MANUAL


def trigger_rule(text: str) -> str:
    """Windsurf and Devin rules: ``trigger: always_on | model_decision | glob | manual``."""
    meta, _ = frontmatter.split(text)
    trigger = frontmatter.as_text(meta.get("trigger")).strip().lower()
    if trigger in ("", "always_on", "always"):
        return ALWAYS
    return MANUAL if trigger == "manual" else CONDITIONAL


def kiro_steering(text: str) -> str:
    """``.kiro/steering/*.md``: ``inclusion: always`` (default) | fileMatch | manual | auto."""
    meta, _ = frontmatter.split(text)
    inclusion = frontmatter.as_text(meta.get("inclusion")).strip().lower()
    if inclusion in ("", "always"):
        return ALWAYS
    return MANUAL if inclusion == "manual" else CONDITIONAL


def continue_rule(text: str) -> str:
    """``.continue/rules``: ``alwaysApply``; otherwise conditional when globs or regex scope it."""
    meta, _ = frontmatter.split(text)
    value = meta.get("alwaysApply")
    if frontmatter.is_true(value):
        return ALWAYS
    if meta.get("globs") or meta.get("regex") or value is not None:
        return CONDITIONAL
    return ALWAYS


def augment_rule(text: str) -> str:
    """``.augment/rules``: ``type: always_apply | manual | agent_requested``."""
    meta, _ = frontmatter.split(text)
    kind = frontmatter.as_text(meta.get("type")).strip().lower()
    if kind in ("", "always_apply", "always"):
        return ALWAYS
    return MANUAL if kind == "manual" else CONDITIONAL


@dataclass(frozen=True)
class Agent:
    id: str
    name: str
    ignore_file: str | None = None  # gitignore-style file in the project root that `sync` writes
    ignore_scope: str = ""  # what that file (or the agent's other mechanism) covers
    markers: tuple[str, ...] = ()  # paths whose presence shows the agent is used here
    legacy_ignore: tuple[str, ...] = ()  # older ignore files, updated by `sync` when present


@dataclass(frozen=True)
class Source:
    """A file (or glob) that agents load without being asked."""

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
            ignore_scope="ask or deny rules for Read and Edit in .claude/settings.json",
            markers=("CLAUDE.md", ".claude", "CLAUDE.local.md"),
        ),
        Agent(
            "codex",
            "OpenAI Codex",
            ignore_scope="no ignore file; a permission profile with filesystem deny rules in "
            "config.toml limits sandboxed commands",
            markers=(".codex",),
        ),
        Agent(
            "gemini",
            "Gemini CLI",
            ignore_file=".geminiignore",
            ignore_scope="read_file refuses; listing and search tools filter; shell is not covered",
            markers=("GEMINI.md", ".gemini", ".geminiignore"),
        ),
        Agent(
            "gemini-code-assist",
            "Gemini Code Assist",
            ignore_file=".aiexclude",
            ignore_scope="completion, generation and chat context in the IDE",
            markers=(".aiexclude",),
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
            ignore_scope="agent file tools, Tab and @-mentions; not the terminal or MCP",
            markers=(".cursor", ".cursorrules", ".cursorignore"),
        ),
        Agent(
            "windsurf",
            "Windsurf (Devin Desktop)",
            ignore_file=".devinignore",
            ignore_scope="indexing, Tab and DeepWiki; not the agent's file tools",
            markers=(".windsurf", ".windsurfrules", ".devin", ".devinignore", ".codeiumignore"),
            legacy_ignore=(".codeiumignore",),
        ),
        Agent(
            "jetbrains",
            "JetBrains AI Assistant and Junie",
            ignore_file=".aiignore",
            ignore_scope="AI Assistant features once .aiignore is enabled; Junie asks first",
            markers=(".aiassistant", ".junie", ".aiignore"),
        ),
        Agent(
            "zed",
            "Zed",
            ignore_scope="no ignore file; private_files and file_scan_exclusions settings",
            markers=(".rules", ".zed"),
        ),
        Agent(
            "cline",
            "Cline",
            ignore_file=".clineignore",
            ignore_scope="file tools, listings, search and common read commands; @-mentions bypass",
            markers=(".clinerules", ".cline", ".clineignore"),
        ),
        Agent(
            "roo",
            "Roo Code",
            ignore_file=".rooignore",
            ignore_scope="file tools, listings and common read commands (project archived 2026)",
            markers=(".roo", ".roorules", ".rooignore"),
        ),
        Agent(
            "kilo",
            "Kilo Code",
            ignore_file=".kilocodeignore",
            ignore_scope="turned into read and edit deny rules; not shell or search",
            markers=(".kilocode", ".kilocodeignore", "kilo.jsonc"),
        ),
        Agent(
            "aider",
            "Aider",
            ignore_file=".aiderignore",
            ignore_scope="files Aider shows in its repository map or lets you add",
            markers=(".aider.conf.yml", ".aiderignore"),
        ),
        Agent(
            "continue",
            "Continue",
            ignore_file=".continueignore",
            ignore_scope="indexing, file walk and search; not read_file",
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
            "kiro",
            "Kiro",
            ignore_file=".kiroignore",
            ignore_scope="reads and search",
            markers=(".kiro", ".kiroignore"),
        ),
        Agent(
            "crush",
            "Crush",
            ignore_file=".crushignore",
            ignore_scope="listing and search; not the view tool",
            markers=("CRUSH.md", ".crushignore"),
        ),
        Agent(
            "warp",
            "Warp",
            ignore_file=".warpindexingignore",
            ignore_scope="indexing only",
            markers=("WARP.md", ".warpindexingignore"),
        ),
        Agent(
            "qwen",
            "Qwen Code",
            ignore_scope="reads .agentignore itself; permissions.deny Read rules also cover shell",
            markers=("QWEN.md", ".qwen", ".qwenignore"),
        ),
        Agent(
            "goose",
            "Goose",
            ignore_scope="no ignore file since mid-2026; per-tool permissions only",
            markers=(".goosehints",),
        ),
        Agent(
            "opencode",
            "OpenCode",
            ignore_scope="no ignore file; read deny rules in the permission settings",
            markers=("opencode.json", "opencode.jsonc", ".opencode"),
        ),
        Agent("amp", "Amp", ignore_scope="no ignore file", markers=(".amp",)),
        Agent(
            "amazonq",
            "Amazon Q Developer",
            ignore_scope="no ignore file; fs_read.deniedPaths in CLI agent settings",
            markers=(".amazonq",),
        ),
        Agent(
            "factory",
            "Factory Droid",
            ignore_scope="no ignore file; sandbox.filesystem.denyRead",
            markers=(".factory",),
        ),
        Agent(
            "antigravity",
            "Antigravity CLI",
            ignore_scope="no ignore file; Strict mode honors .gitignore",
        ),
        Agent("openhands", "OpenHands", ignore_scope="no ignore file", markers=(".openhands",)),
        Agent(
            "trae",
            "Trae",
            ignore_scope="indexing ignore file being discontinued",
            markers=(".trae",),
        ),
        Agent(
            "tabnine",
            "Tabnine",
            ignore_scope="no ignore file in the IDE; the CLI's .tabnineignore ends with the CLI",
            markers=(".tabnine", "TABNINE.md"),
        ),
    ]
}

SHORT_NAMES = {
    "codex": "Codex",
    "copilot": "Copilot",
    "jetbrains": "JetBrains",
    "windsurf": "Windsurf",
    "gemini-code-assist": "Code Assist",
    "amazonq": "Amazon Q",
    "augment": "Augment",
    "factory": "Droid",
    "antigravity": "Antigravity",
}

# Agents that read AGENTS.md from the project root (besides the FIRST_MATCH fallbacks).
AGENTS_MD_READERS: tuple[str, ...] = (
    "cursor", "copilot", "windsurf", "jetbrains", "cline", "goose", "crush", "kiro", "augment",
    "qwen", "factory", "openhands", "antigravity",
)  # fmt: skip

# Project files loaded at the start of a session (paths relative to the project root). Files that
# an agent reads only as a fallback, or only the first of a list, are in FIRST_MATCH instead.
PROJECT_SOURCES: list[Source] = [
    Source("CLAUDE.md", ("claude", "cursor", "copilot", "windsurf", "augment", "crush", "factory")),
    Source(".claude/CLAUDE.md", ("claude", "copilot")),
    Source("CLAUDE.local.md", ("claude", "crush"), note="personal; keep it out of Git"),
    Source(".claude/rules/**/*.md", ("claude", "amp"), paths_rule),
    Source("AGENTS.md", AGENTS_MD_READERS),
    Source("AGENTS.local.md", ("windsurf", "roo"), note="personal; keep it out of Git"),
    Source("AGENT.md", ("windsurf", "openhands")),
    Source("GEMINI.md", ("gemini", "copilot", "crush", "antigravity")),
    Source(".github/copilot-instructions.md", ("copilot", "crush")),
    Source(".github/instructions/**/*.instructions.md", ("copilot",), copilot_instructions),
    Source(".cursor/rules/**/*.mdc", ("cursor", "cline", "crush", "windsurf"), cursor_rule),
    Source(".cursorrules", ("cursor", "cline", "crush", "openhands"), note="legacy"),
    Source(".windsurf/rules/**/*.md", ("windsurf",), trigger_rule),
    Source(".windsurfrules", ("windsurf", "cline"), note="legacy"),
    Source(".windsurf/global_rules.md", ("windsurf",), note="legacy"),
    Source(".devin/rules/**/*.md", ("windsurf",), trigger_rule),
    Source(".devin/global_rules.md", ("windsurf",)),
    Source(".junie/AGENTS.md", ("jetbrains",)),
    Source(".junie/guidelines.md", ("jetbrains",)),
    Source(".junie/playbook.md", ("jetbrains",)),
    Source(".junie/rules/**/*.md", ("jetbrains",)),
    Source(".aiassistant/rules/**/*.md", ("jetbrains",)),
    Source(".clinerules", ("cline", "roo")),
    Source(".clinerules/**/*.md", ("cline",), paths_rule),
    Source(".cline/rules/**/*.md", ("cline",), paths_rule),
    Source(".roorules", ("roo",)),
    Source(".roo/rules/**/*", ("roo",)),
    Source(".kilocode/rules/**/*", ("kilo",), note="legacy"),
    Source(".continue/rules/**/*.md", ("continue",), continue_rule),
    Source(".augment/rules/**/*.md", ("augment",), augment_rule),
    Source(".augment-guidelines", ("augment",), note="legacy"),
    Source(".amazonq/rules/**/*.md", ("amazonq",)),
    Source("AmazonQ.md", ("amazonq",)),
    Source(".kiro/steering/**/*.md", ("kiro",), kiro_steering),
    Source(".goosehints", ("goose",)),
    Source("CRUSH.md", ("crush",)),
    Source("QWEN.md", ("qwen",)),
    Source(".qwen/QWEN.local.md", ("qwen",), note="personal; keep it out of Git"),
    Source(".qwen/rules/**/*.md", ("qwen",)),
    Source(".openhands/microagents/repo.md", ("openhands",)),
    Source(".tabnine/guidelines/**/*.md", ("tabnine",)),
    Source("TABNINE.md", ("tabnine",)),
    Source(".agents/rules/**/*.md", ("antigravity",)),
    Source(".trae/rules/**/*.md", ("trae",), cursor_rule),
]

# Agents that load only the first existing file of a list (fallbacks), from the project root.
FIRST_MATCH: dict[str, tuple[str, ...]] = {
    "codex": ("AGENTS.override.md", "AGENTS.md"),
    "zed": (
        ".rules", ".cursorrules", ".windsurfrules", ".clinerules",
        ".github/copilot-instructions.md", "AGENT.md", "AGENTS.md", "CLAUDE.md", "GEMINI.md",
    ),
    "roo": ("AGENTS.md", "AGENT.md"),
    "continue": ("AGENTS.md", "AGENT.md", "CLAUDE.md"),
    "kilo": ("AGENTS.md", "AGENT.md", "CLAUDE.md"),
    "opencode": ("AGENTS.md", "CLAUDE.md"),
    "amp": ("AGENTS.md", "AGENT.md", "CLAUDE.md"),
    "warp": ("WARP.md", "AGENTS.md"),
    "gemini-code-assist": ("GEMINI.md", "AGENT.md"),
}  # fmt: skip

# The same, for files in the home directory.
HOME_FIRST_MATCH: dict[str, tuple[str, ...]] = {
    "codex": ("~/.codex/AGENTS.override.md", "~/.codex/AGENTS.md"),
    "opencode": ("~/.config/opencode/AGENTS.md", "~/.claude/CLAUDE.md"),
    "kilo": ("~/.config/kilo/AGENTS.md", "~/.claude/CLAUDE.md"),
}

# Agents that read instruction files from the directories above the project, and which files.
# Claude Code goes up to the filesystem root; the others stop at the home directory.
PARENT_FILES: dict[str, tuple[str, ...]] = {
    "CLAUDE.md": ("claude",),
    "CLAUDE.local.md": ("claude",),
    "AGENTS.md": ("opencode", "amp"),
}
PARENT_AGENTS_ABOVE_HOME = frozenset({"claude"})

# Managed (organization-wide) instruction files outside the home directory.
SYSTEM_FILES: dict[str, tuple[str, ...]] = {
    "/Library/Application Support/ClaudeCode/CLAUDE.md": ("claude",),
    "/etc/claude-code/CLAUDE.md": ("claude",),
    "C:/Program Files/ClaudeCode/CLAUDE.md": ("claude",),
}

# Files in the user's home directory loaded in every project.
HOME_SOURCES: list[Source] = [
    Source("~/.claude/CLAUDE.md", ("claude",)),
    Source("~/.claude/rules/**/*.md", ("claude",), paths_rule),
    Source("~/.gemini/GEMINI.md", ("gemini", "antigravity")),
    Source("~/.gemini/AGENTS.md", ("antigravity",)),
    Source("~/.gemini/config/AGENTS.md", ("antigravity",)),
    Source("~/.gemini/config/GEMINI.md", ("antigravity",)),
    Source("~/.gemini/config/rules/**/*.md", ("antigravity",)),
    Source("~/.copilot/copilot-instructions.md", ("copilot",)),
    Source("~/.copilot/instructions/**/*.instructions.md", ("copilot",)),
    Source("~/.cursor/rules/**/*.mdc", ("cursor",), cursor_rule),
    Source("~/.devin/global_rules.md", ("windsurf",)),
    Source("~/.devin/rules/**/*.md", ("windsurf",), trigger_rule),
    Source("~/.config/devin/AGENTS.md", ("windsurf",)),
    Source("~/.codeium/windsurf/memories/global_rules.md", ("windsurf",), note="legacy"),
    Source("~/.junie/AGENTS.md", ("jetbrains",)),
    Source("~/.config/zed/AGENTS.md", ("zed",)),
    Source("~/.cline/rules/**/*.md", ("cline",), paths_rule),
    Source("~/Documents/Cline/Rules/**/*.md", ("cline",), paths_rule),
    Source("~/Cline/Rules/**/*.md", ("cline",), paths_rule),
    Source("~/.agents/AGENTS.md", ("cline", "warp", "goose")),
    Source("~/.roo/rules/**/*", ("roo",)),
    Source("~/.config/amp/AGENTS.md", ("amp",)),
    Source("~/.config/AGENTS.md", ("amp", "crush")),
    Source("~/.config/goose/.goosehints", ("goose",)),
    Source("~/.config/goose/AGENTS.md", ("goose",)),
    Source("~/.config/crush/CRUSH.md", ("crush",)),
    Source("~/.kiro/steering/**/*.md", ("kiro",), kiro_steering),
    Source("~/.augment/rules/**/*.md", ("augment",)),
    Source("~/.augment/user-guidelines.md", ("augment",)),
    Source("~/.qwen/QWEN.md", ("qwen",)),
    Source("~/.qwen/AGENTS.md", ("qwen",)),
    Source("~/.tabnine/agent/TABNINE.md", ("tabnine",)),
]

# Agents whose instruction files support ``@path`` imports, with the maximum import depth.
IMPORT_DEPTH: dict[str, int] = {"claude": 4, "gemini": 5, "qwen": 5, "amp": 5, "goose": 3}

# Claude Code reads AGENTS.md only when no CLAUDE.md or CLAUDE.local.md is in the hierarchy.
CLAUDE_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md")


def agent_name(agent_id: str) -> str:
    agent = AGENTS.get(agent_id)
    return agent.name if agent else agent_id


def short_name(agent_id: str) -> str:
    return SHORT_NAMES.get(agent_id) or agent_name(agent_id)


def ignore_targets() -> dict[str, Agent]:
    """Agents that read a gitignore-style ignore file in the project root."""
    return {a.id: a for a in AGENTS.values() if a.ignore_file}
