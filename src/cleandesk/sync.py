"""Sync one ignore list (.agentignore) to every agent's own exclusion mechanism."""

from __future__ import annotations

import difflib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cleandesk import registry
from cleandesk.ignorefile import parse_line
from cleandesk.project import AGENTIGNORE, Project

BEGIN = f"# >>> cleandesk: generated from {AGENTIGNORE}; edit that file, then run `cleandesk sync`"
END = "# <<< cleandesk"
CLAUDE_SETTINGS = ".claude/settings.json"


class SyncError(ValueError):
    """Raised when a target file cannot be updated safely."""


@dataclass
class Change:
    path: str
    target: str
    old: str | None
    new: str

    @property
    def changed(self) -> bool:
        return self.old != self.new

    def diff(self) -> str:
        return "".join(
            difflib.unified_diff(
                (self.old or "").splitlines(keepends=True),
                self.new.splitlines(keepends=True),
                fromfile=f"a/{self.path}" if self.old is not None else "/dev/null",
                tofile=f"b/{self.path}",
            )
        )


@dataclass
class SyncPlan:
    changes: list[Change] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    skipped_patterns: list[str] = field(default_factory=list)

    @property
    def pending(self) -> list[Change]:
        return [c for c in self.changes if c.changed]


def pattern_lines(project: Project) -> list[str]:
    """The effective pattern lines of .agentignore (comments and blank lines removed)."""
    path = project.root / AGENTIGNORE
    if not path.is_file():
        raise SyncError(f"no {AGENTIGNORE} in {project.root} (run `cleandesk init` first)")
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if parse_line(line) is not None]


def detect_targets(project: Project) -> list[str]:
    """Agents that appear to be used in this project (by marker files)."""
    found: list[str] = []
    for agent in registry.AGENTS.values():
        markers = [*agent.markers, *([agent.ignore_file] if agent.ignore_file else [])]
        if any((project.root / marker).exists() for marker in markers):
            found.append(agent.id)
    return found


def render_block(lines: list[str]) -> str:
    return "\n".join([BEGIN, *lines, END]) + "\n"


def update_ignore_file(existing: str | None, lines: list[str]) -> str:
    """Insert or replace the managed block, keeping everything else in the file."""
    block = render_block(lines)
    if existing is None or not existing.strip():
        return block
    start = existing.find(BEGIN)
    end = existing.find(END, start if start >= 0 else 0)
    if start >= 0 and end >= 0:
        end_of_line = existing.find("\n", end)
        tail = existing[end_of_line + 1 :] if end_of_line >= 0 else ""
        return existing[:start] + block + tail
    sep = "" if existing.endswith("\n") else "\n"
    return existing + sep + "\n" + block


def claude_rule_paths(project: Project, lines: list[str]) -> tuple[list[str], list[str]]:
    """Translate gitignore patterns into Claude Code permission-rule paths.

    Returns ``(paths, skipped)``. Negated patterns cannot be expressed and are skipped.
    """
    paths: list[str] = []
    skipped: list[str] = []
    for line in lines:
        pattern = parse_line(line)
        if pattern is None:
            continue
        if pattern.negated:
            skipped.append(line)
            continue
        text = line.strip()
        if text.startswith("\\"):
            text = text[1:]
        dir_only = text.endswith("/")
        text = text.rstrip("/")
        literal = not any(ch in text for ch in "*?[")
        if not dir_only and literal and (project.root / text.lstrip("/")).is_dir():
            dir_only = True
        rule = ("/" + text.lstrip("/")) if pattern.anchored else text
        if dir_only:
            rule += "/**"
        if rule not in paths:
            paths.append(rule)
    return paths, skipped


# Secret files are always denied in Claude Code, whatever the mode chosen for other paths.
SECRET_PATTERNS = frozenset(
    {
        ".env", ".env.*", ".env.local", ".env.*.local", "*.pem", "*.key", "*.p12", "*.pfx",
        "id_rsa*", "id_dsa*", "id_ecdsa*", "id_ed25519*", "*.keystore", "*.jks", ".netrc",
        ".pypirc", "credentials.json", "secrets.yml", "secrets.yaml",
    }
)  # fmt: skip
CLAUDE_STATE = ".claude/cleandesk-rules.json"


def is_secret_pattern(line: str) -> bool:
    text = line.strip().lstrip("/").removeprefix("**/")
    return text in SECRET_PATTERNS


def claude_rules(
    project: Project, lines: list[str], mode: str
) -> tuple[dict[str, list[str]], list[str]]:
    """Permission rules for each list (``ask``/``deny``) and the patterns that were skipped."""
    rules: dict[str, list[str]] = {"ask": [], "deny": []}
    skipped: list[str] = []
    for line in lines:
        paths, skip = claude_rule_paths(project, [line])
        skipped.extend(skip)
        target = "deny" if is_secret_pattern(line) else mode
        for path in paths:
            for tool in ("Read", "Edit"):
                rule = f"{tool}({path})"
                if rule not in rules[target]:
                    rules[target].append(rule)
    return rules, skipped


def previous_rules(existing_state: str | None) -> list[str]:
    """Rules written by the last `sync` (from .claude/cleandesk-rules.json)."""
    if not existing_state:
        return []
    try:
        data = json.loads(existing_state)
    except ValueError:
        return []
    rules = data.get("rules") if isinstance(data, dict) else None
    return [r for r in rules if isinstance(r, str)] if isinstance(rules, list) else []


def render_state(rules: dict[str, list[str]]) -> str:
    data = {
        "comment": "Rules written by `cleandesk sync`; it removes them again when they go stale.",
        "rules": sorted({*rules["ask"], *rules["deny"]}),
    }
    return json.dumps(data, indent=2) + "\n"


def update_claude_settings(
    existing: str | None, rules: dict[str, list[str]], previous: list[str] | None = None
) -> str:
    """Write ``rules`` into permissions.ask and .deny, replacing the rules written last time.

    Rules that the last `sync` wrote (``previous``) but that are no longer generated, or that
    moved to the other list, are removed; every other rule and setting is kept.
    """
    data: dict[str, Any]
    indent = 2
    if existing is None or not existing.strip():
        data = {}
    else:
        try:
            loaded = json.loads(existing)
        except ValueError as exc:
            raise SyncError(f"{CLAUDE_SETTINGS} is not valid JSON ({exc}); fix it first") from None
        if not isinstance(loaded, dict):
            raise SyncError(f"{CLAUDE_SETTINGS} must contain a JSON object")
        data = loaded
        second = existing.splitlines()[1] if len(existing.splitlines()) > 1 else ""
        indent = (len(second) - len(second.lstrip(" "))) or 2
    permissions = data.setdefault("permissions", {})
    if not isinstance(permissions, dict):
        raise SyncError(f"{CLAUDE_SETTINGS}: 'permissions' must be an object")
    stale = set(previous or ())
    for key in ("ask", "deny"):
        wanted = rules.get(key, [])
        if key not in permissions and not wanted:
            continue
        current = permissions.setdefault(key, [])
        if not isinstance(current, list):
            raise SyncError(f"{CLAUDE_SETTINGS}: 'permissions.{key}' must be a list")
        kept = [r for r in current if not (r in stale and r not in wanted)]
        kept.extend(r for r in wanted if r not in kept)
        permissions[key] = kept
    return json.dumps(data, indent=indent, ensure_ascii=False) + "\n"


def copilot_paths(lines: list[str]) -> list[str]:
    """Translate gitignore patterns into Copilot content-exclusion paths (fnmatch, rooted)."""
    out: list[str] = []
    for line in lines:
        pattern = parse_line(line)
        if pattern is None or pattern.negated:
            continue
        text = line.strip().removeprefix("\\").rstrip("/")
        body = text.lstrip("/")
        if pattern.dir_only:
            body += "/**"
        path = "/" + body if pattern.anchored else ("**/" + body if pattern.dir_only else body)
        if path not in out:
            out.append(path)
    return out


def plan_sync(
    project: Project, targets: list[str] | None = None, *, claude_mode: str | None = None
) -> SyncPlan:
    lines = pattern_lines(project)
    plan = SyncPlan()
    chosen = targets if targets is not None else (project.config.targets or detect_targets(project))
    unknown = [t for t in chosen if t not in registry.AGENTS]
    if unknown:
        raise SyncError(f"unknown target(s): {', '.join(unknown)}")
    mode = claude_mode or project.config.claude_mode
    for target in chosen:
        agent = registry.AGENTS[target]
        if agent.ignore_file:
            legacy = [f for f in agent.legacy_ignore if (project.root / f).is_file()]
            for name in (agent.ignore_file, *legacy):
                old = _read(project.root / name)
                plan.changes.append(Change(name, target, old, update_ignore_file(old, lines)))
        elif target == "claude":
            rules, skipped = claude_rules(project, lines, mode)
            plan.skipped_patterns.extend(skipped)
            old_state = _read(project.root / CLAUDE_STATE)
            old = _read(project.root / CLAUDE_SETTINGS)
            new = update_claude_settings(old, rules, previous_rules(old_state))
            plan.changes.append(Change(CLAUDE_SETTINGS, target, old, new))
            plan.changes.append(Change(CLAUDE_STATE, target, old_state, render_state(rules)))
        elif target == "copilot":
            paths = ", ".join(f'"{p}"' for p in copilot_paths(lines))
            plan.notes.append(
                "GitHub Copilot: content exclusion is a GitHub setting (repository settings, "
                f"Copilot, Content exclusion). Add, after checking the syntax: {paths}"
            )
        else:
            scope = agent.ignore_scope or "see docs/agents.md"
            prefix = "" if scope.startswith("no ignore file") else "no ignore file to write; "
            plan.notes.append(f"{agent.name}: {prefix}{scope}")
    return plan


def apply_sync(project: Project, plan: SyncPlan) -> list[str]:
    written: list[str] = []
    for change in plan.pending:
        path = project.root / change.path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(change.new, encoding="utf-8", newline="\n")
        written.append(change.path)
    return written


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
