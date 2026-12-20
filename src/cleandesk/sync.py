"""Sync one ignore list (.agentignore) to every agent's own exclusion mechanism."""

from __future__ import annotations

import difflib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cleandesk import registry
from cleandesk.ignorefile import parse_line, read_lines
from cleandesk.project import AGENTIGNORE, Project, refuse_home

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
    return [line.strip() for line in read_lines(path) if parse_line(line) is not None]


def detect_targets(project: Project) -> list[str]:
    """Agents that appear to be used in this project (by marker files)."""
    found: list[str] = []
    for agent in registry.AGENTS.values():
        markers = [*agent.markers, *([agent.ignore_file] if agent.ignore_file else [])]
        if any((project.root / marker).exists() for marker in markers):
            found.append(agent.id)
    return found


def render_block(lines: list[str], newline: str = "\n") -> str:
    return newline.join([BEGIN, *lines, END]) + newline


def update_ignore_file(existing: str | None, lines: list[str], name: str = "the file") -> str:
    """Insert or replace the managed block, keeping everything else in the file.

    Refuses to guess when the markers are damaged, so that no user line is ever removed.
    """
    if existing is None or not existing.strip():
        return render_block(lines)
    newline = "\r\n" if "\r\n" in existing else "\n"
    block = render_block(lines, newline)
    starts = existing.count(BEGIN)
    if starts == 0:
        sep = "" if existing.endswith("\n") else newline
        return existing + sep + newline + block
    start = existing.find(BEGIN)
    end = existing.find(END, start)
    if starts > 1 or end < 0 or existing.count(END) != 1:
        raise SyncError(
            f"{name}: the cleandesk block markers are damaged (a start or end line is missing or "
            "repeated); fix the file by hand, then run sync again"
        )
    end_of_line = existing.find("\n", end)
    tail = existing[end_of_line + 1 :] if end_of_line >= 0 else ""
    return existing[:start] + block + tail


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


def previous_rules(existing_state: str | None) -> dict[str, list[str]]:
    """The rules the last `sync` added, per list (from .claude/cleandesk-rules.json)."""
    owned: dict[str, list[str]] = {"ask": [], "deny": []}
    if not existing_state:
        return owned
    try:
        data = json.loads(existing_state)
    except ValueError:
        return owned
    if isinstance(data, dict):
        for key in owned:
            values = data.get(key)
            if isinstance(values, list):
                owned[key] = [r for r in values if isinstance(r, str)]
    return owned


def render_state(owned: dict[str, list[str]]) -> str:
    data = {
        "comment": "Rules that `cleandesk sync` added; it removes them again when they go stale.",
        "ask": owned.get("ask", []),
        "deny": owned.get("deny", []),
    }
    return json.dumps(data, indent=2) + "\n"


def merge_claude_settings(
    existing: str | None,
    rules: dict[str, list[str]],
    previous: dict[str, list[str]] | None = None,
) -> tuple[str, dict[str, list[str]]]:
    """Write ``rules`` into permissions.ask and .deny; return the new text and the rules owned.

    Only rules that `sync` added itself (``previous``) are ever removed, and only from the list it
    added them to. A rule the user wrote is never removed, even when `sync` would write the same.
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
    previous = previous or {}
    owned: dict[str, list[str]] = {"ask": [], "deny": []}
    for key in ("ask", "deny"):
        wanted = rules.get(key, [])
        mine = set(previous.get(key, []))
        if key not in permissions and not wanted:
            continue
        current = permissions.setdefault(key, [])
        if not isinstance(current, list):
            raise SyncError(f"{CLAUDE_SETTINGS}: 'permissions.{key}' must be a list")
        kept = [r for r in current if not (r in mine and r not in wanted)]
        for rule in wanted:
            if rule not in kept:
                kept.append(rule)
                owned[key].append(rule)
            elif rule in mine:
                owned[key].append(rule)
        permissions[key] = kept
    return json.dumps(data, indent=indent, ensure_ascii=False) + "\n", owned


def update_claude_settings(
    existing: str | None,
    rules: dict[str, list[str]],
    previous: dict[str, list[str]] | None = None,
) -> str:
    """:func:`merge_claude_settings` without the ownership record."""
    return merge_claude_settings(existing, rules, previous)[0]


def copilot_paths(lines: list[str], root: Path | None = None) -> list[str]:
    """Translate gitignore patterns into Copilot content-exclusion paths (fnmatch, rooted)."""
    out: list[str] = []
    for line in lines:
        pattern = parse_line(line)
        if pattern is None or pattern.negated:
            continue
        text = line.strip().removeprefix("\\").rstrip("/")
        body = text.lstrip("/")
        literal = not any(ch in body for ch in "*?[")
        is_dir = pattern.dir_only or (root is not None and literal and (root / body).is_dir())
        if is_dir:
            body += "/**"
        path = "/" + body if pattern.anchored else ("**/" + body if is_dir else body)
        if path not in out:
            out.append(path)
    return out


def plan_sync(
    project: Project, targets: list[str] | None = None, *, claude_mode: str | None = None
) -> SyncPlan:
    refuse_home(project.root)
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
                new = update_ignore_file(old, lines, name)
                plan.changes.append(Change(name, target, old, new))
        elif target == "claude":
            rules, skipped = claude_rules(project, lines, mode)
            plan.skipped_patterns.extend(skipped)
            old_state = _read(project.root / CLAUDE_STATE)
            old = _read(project.root / CLAUDE_SETTINGS)
            new, owned = merge_claude_settings(old, rules, previous_rules(old_state))
            plan.changes.append(Change(CLAUDE_SETTINGS, target, old, new))
            plan.changes.append(Change(CLAUDE_STATE, target, old_state, render_state(owned)))
        elif target == "copilot":
            paths = ", ".join(f'"{p}"' for p in copilot_paths(lines, project.root))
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
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("w", encoding="utf-8", newline="") as fh:
                fh.write(change.new)
        except OSError as exc:
            raise SyncError(f"cannot write {change.path}: {exc.strerror}") from None
        written.append(change.path)
    return written


def _read(path: Path) -> str | None:
    """Read a target file exactly (line endings kept), or None if it does not exist."""
    try:
        with path.open(encoding="utf-8", newline="") as fh:
            return fh.read()
    except FileNotFoundError:
        return None
    except UnicodeDecodeError:
        raise SyncError(f"{path.name} is not UTF-8 text; fix it by hand") from None
    except OSError as exc:
        raise SyncError(f"cannot read {path.name}: {exc.strerror}") from None
