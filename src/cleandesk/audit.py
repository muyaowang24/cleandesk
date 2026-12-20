"""Audit what agents load automatically from a project and the user's home directory."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from cleandesk import frontmatter, registry
from cleandesk.detect import (
    ERROR,
    INFO,
    WARNING,
    Finding,
    LineIndex,
    find_html_comments,
    find_invisible,
    find_personal,
    find_secrets,
    mask_fences,
)
from cleandesk.ignorefile import IgnoreSpec
from cleandesk.project import READABLE_DOCUMENTS, Project, git_files, read_text
from cleandesk.terms import TermList, count_hits
from cleandesk.tokens import estimate_tokens

MEMORY_MAX_LINES = 200
MEMORY_MAX_BYTES = 25_000


@dataclass
class LoadedFile:
    """A file that some agent puts into its context without being asked."""

    path: Path
    display: str
    scope: str  # project, parent, home, import, memory, skill, subagent
    agents: tuple[str, ...]
    when: str
    tokens: int = 0
    lines: int = 0
    findings: list[Finding] = field(default_factory=list)
    term_hits: int = 0
    imported_by: str | None = None
    note: str = ""


@dataclass
class AuditReport:
    root: Path
    files: list[LoadedFile] = field(default_factory=list)
    project_findings: list[tuple[str, Finding]] = field(default_factory=list)
    mcp_servers: dict[str, list[str]] = field(default_factory=dict)
    documents_on_desk: list[str] = field(default_factory=list)
    terms_source: str | None = None
    budget: int = 0
    scanned_all: int = 0

    def always_tokens(self) -> dict[str, int]:
        """Estimated tokens each agent loads at the start of every session."""
        totals: dict[str, int] = {}
        for f in self.files:
            if f.when != registry.ALWAYS:
                continue
            for agent in f.agents:
                totals[agent] = totals.get(agent, 0) + f.tokens
        return dict(sorted(totals.items(), key=lambda kv: (-kv[1], kv[0])))

    def all_findings(self) -> list[tuple[str, Finding]]:
        out = [(f.display, finding) for f in self.files for finding in f.findings]
        out.extend(self.project_findings)
        if self.budget:
            over = {a: n for a, n in self.always_tokens().items() if n > self.budget}
            if over:
                names = ", ".join(registry.agent_name(a) for a in over)
                message = (
                    f"up to {max(over.values()):,} tokens load at session start, over the "
                    f"budget of {self.budget:,} ({names})"
                )
                out.append(("(budget)", Finding(0, "budget", message, ERROR)))
        return out

    def count(self, severity: str) -> int:
        return sum(1 for _, f in self.all_findings() if f.severity == severity)


_CODE_SPAN_RE = re.compile(r"`[^`\n]*`")
_IMPORT_RE = re.compile(r"(?<![\w@`'\"/])@((?:\\ |[^\s`'\"()\[\]<>])+)")


def find_imports(text: str) -> list[tuple[int, str]]:
    """``@path`` imports outside code fences and code spans, as ``(line, path)``."""

    def blank(match: re.Match[str]) -> str:
        return re.sub(r"[^\n]", " ", match.group(0))

    masked = _CODE_SPAN_RE.sub(blank, mask_fences(text))
    index = LineIndex(masked)
    out: list[tuple[int, str]] = []
    for match in _IMPORT_RE.finditer(masked):
        raw = match.group(1).rstrip(".,;:!?)")
        if any(ch in raw for ch in "*?["):
            continue  # a glob mention such as @docs/*.md, not an import
        explicit = raw.startswith(("./", "../", "~/", "/"))
        if not explicit and "." not in raw.rsplit("/", 1)[-1]:
            continue  # a mention (@user) or a package name (@scope/name), not a file
        out.append((index.line(match.start()), raw.replace("\\ ", " ")))
    return out


def _note(entry: LoadedFile, finding: Finding) -> None:
    """Add a finding once (imports can be followed again for new readers)."""
    if finding not in entry.findings:
        entry.findings.append(finding)


def _safe_resolve(path: Path) -> Path | None:
    """``path.resolve()``, or None for symbolic-link loops and similar errors."""
    try:
        return path.resolve()
    except (OSError, RuntimeError):
        return None


def claude_project_dir_name(root: Path) -> str:
    """Directory name Claude Code uses under ~/.claude/projects (observed, not documented)."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(root))


class Auditor:
    def __init__(
        self,
        project: Project,
        *,
        home: Path | None = None,
        include_home: bool = True,
        terms: TermList | None = None,
    ) -> None:
        self.project = project
        self.home = home if home is not None else Path.home()
        self.include_home = include_home
        self.terms = terms
        self.report = AuditReport(root=project.root, budget=project.config.budget)
        self.report.terms_source = terms.source if terms else None
        self._entries: dict[Path, LoadedFile] = {}
        self._shared: set[str] | None = None
        self._shared_all = False

    # Discovery -----------------------------------------------------------------------------

    def run(self, scan_all: bool = False) -> AuditReport:
        root = self.project.root
        parents = list(self._parent_files())
        has_claude_md = any((root / name).is_file() for name in registry.CLAUDE_FILES)
        has_claude_md |= any("claude" in agents for _, agents in parents)

        found: dict[Path, tuple[set[str], registry.Classifier, str]] = {}
        for source in registry.PROJECT_SOURCES:
            for path in self._glob(root, source.pattern):
                agents, _, _ = found.setdefault(path, (set(), source.classify, source.note))
                agents.update(source.agents)
        for agent, names in registry.FIRST_MATCH.items():
            first = next((root / n for n in names if (root / n).is_file()), None)
            if first is not None:
                found.setdefault(first, (set(), registry.always, ""))[0].add(agent)
        agents_md = root / "AGENTS.md"
        if not has_claude_md and agents_md in found:
            found[agents_md][0].add("claude")
        order = {agent_id: i for i, agent_id in enumerate(registry.AGENTS)}
        for path, (agents, classify, note) in found.items():
            ordered = tuple(sorted(agents, key=lambda a: order.get(a, len(order))))
            self._add(path, "project", ordered, classify, note=note)

        if self.include_home:
            for path, readers in parents:
                self._add(path, "parent", readers, registry.always)
            for raw, readers in registry.SYSTEM_FILES.items():
                system = Path(raw)
                if system.is_file():
                    self._add(system, "managed", readers, registry.always)
            for source in registry.HOME_SOURCES:
                base, pattern = self.home, source.pattern.removeprefix("~/")
                for path in self._glob(base, pattern):
                    self._add(path, "home", source.agents, source.classify)
            for agent, names in registry.HOME_FIRST_MATCH.items():
                candidates = (self.home / n.removeprefix("~/") for n in names)
                first = next((c for c in candidates if c.is_file()), None)
                if first is not None:
                    self._add(first, "home", (agent,), registry.always)
            self._add_memory()
            self._add_skills(self.home / ".claude" / "skills", "home")
            self._add_subagents(self.home / ".claude" / "agents", "home")

        self._add_skills(root / ".claude" / "skills", "project")
        self._add_subagents(root / ".claude" / "agents", "project")
        self._read_mcp()
        self.report.documents_on_desk = [
            rel for rel in self.project.files() if Path(rel).suffix.lower() in READABLE_DOCUMENTS
        ]
        if scan_all:
            self._scan_all()
        return self.report

    def _parent_files(self) -> Iterable[tuple[Path, tuple[str, ...]]]:
        """Instruction files in the directories above the root, with the agents that read them.

        Claude Code reads up to the filesystem root (not ``/`` itself); OpenCode and Amp stop at
        the home directory.
        """
        home = self.home.resolve()
        for directory in self.project.root.parents:
            if directory.parent == directory:
                break
            within_home = directory == home or home in directory.parents
            for name, readers in registry.PARENT_FILES.items():
                path = directory / name
                if not path.is_file():
                    continue
                agents = tuple(
                    a for a in readers if within_home or a in registry.PARENT_AGENTS_ABOVE_HOME
                )
                if agents:
                    yield path, agents

    def _glob(self, base: Path, pattern: str) -> list[Path]:
        if not any(ch in pattern for ch in "*?["):
            path = base / pattern
            return [path] if path.is_file() else []
        spec = IgnoreSpec.from_lines(["/" + pattern])
        fixed = pattern.split("*", 1)[0].rsplit("/", 1)[0]
        start = base / fixed if fixed else base
        if not start.is_dir():
            return []
        found: list[Path] = []
        seen: set[str] = set()
        for dirpath, dirnames, filenames in os.walk(start, followlinks=True):
            real = os.path.realpath(dirpath)
            if real in seen:
                dirnames[:] = []
                continue
            seen.add(real)
            dirnames[:] = sorted(d for d in dirnames if d not in (".git", "node_modules"))
            for name in sorted(filenames):
                path = Path(dirpath) / name
                rel = os.path.relpath(path, base).replace(os.sep, "/")
                if spec.match(rel):
                    found.append(path)
        return found

    def _display(self, path: Path) -> str:
        try:
            return path.relative_to(self.project.root).as_posix()
        except ValueError:
            pass
        try:
            return "~/" + path.relative_to(self.home).as_posix()
        except ValueError:
            return path.as_posix()

    def _add(
        self,
        path: Path,
        scope: str,
        agents: tuple[str, ...],
        classify: registry.Classifier,
        *,
        imported_by: str | None = None,
        note: str = "",
        depth: int = 0,
        text: str | None = None,
        when: str | None = None,
    ) -> LoadedFile | None:
        resolved = _safe_resolve(path)
        if resolved is None:
            return None
        existing = self._entries.get(resolved)
        if existing is not None:  # loaded another way too: count it once, for every reader
            added = tuple(a for a in agents if a not in existing.agents)
            existing.agents = (*existing.agents, *added)
            importing = tuple(a for a in added if registry.IMPORT_DEPTH.get(a, 0) > depth)
            if importing:  # new readers that follow imports: credit what they import too
                known, _ = read_text(path, self.project.config.max_bytes)
                if known is not None:
                    self._follow_imports(existing, known, importing, depth)
            return None
        if text is None:
            text, reason = read_text(path, self.project.config.max_bytes)
            if text is None:
                return self._add_unreadable(
                    path, resolved, scope, agents, reason=reason, imported_by=imported_by
                )
        entry = LoadedFile(
            path=path,
            display=self._display(path),
            scope=scope,
            agents=agents,
            when=when or classify(text),
            tokens=estimate_tokens(text),
            lines=text.count("\n") + (0 if text.endswith("\n") or not text else 1),
            imported_by=imported_by,
            note=note,
        )
        entry.findings = self._inspect(
            text, path, claude_only=set(agents) == {"claude"}, shared=self._is_shared(path)
        )
        if self.terms:
            entry.term_hits = sum(count_hits(text, self.terms).values())
            if entry.term_hits:
                entry.findings.append(
                    Finding(
                        0,
                        "terms",
                        f"{entry.term_hits} term-list hit{'s' if entry.term_hits != 1 else ''} "
                        "in a file loaded every session",
                        ERROR,
                    )
                )
        self.report.files.append(entry)
        self._entries[resolved] = entry
        # Follow imports one level deeper, for the agents whose import depth reaches it.
        importing = tuple(a for a in agents if registry.IMPORT_DEPTH.get(a, 0) > depth)
        if importing:
            self._follow_imports(entry, text, importing, depth)
        return entry

    def _add_unreadable(
        self,
        path: Path,
        resolved: Path,
        scope: str,
        agents: tuple[str, ...],
        *,
        reason: str | None,
        imported_by: str | None,
    ) -> LoadedFile:
        """List a file that loads but cannot be inspected, so that its cost stays visible."""
        try:
            size = path.stat().st_size
        except OSError:
            size = 0
        if reason == "too large":
            message = (
                f"{size:,} bytes, too large to inspect (limit {self.project.config.max_bytes:,})"
            )
        elif reason == "binary":
            message = "not plain UTF-8 text; not inspected"
        else:
            message = "cannot be read; not inspected"
        entry = LoadedFile(
            path=path,
            display=self._display(path),
            scope=scope,
            agents=agents,
            when=registry.ALWAYS,
            tokens=size // 4,
            imported_by=imported_by,
            findings=[Finding(0, "unreadable", message, WARNING)],
        )
        self.report.files.append(entry)
        self._entries[resolved] = entry
        return entry

    def _is_shared(self, path: Path) -> bool:
        """True for project files that Git would commit (personal data there gets published)."""
        resolved = _safe_resolve(path)
        rel = self._relative_to_root(resolved) if resolved is not None else None
        if rel is None:
            return False
        if self._shared is None:
            visible = git_files(self.project.root) if self.project.is_git else None
            self._shared = set(visible) if visible is not None else set()
            self._shared_all = visible is None
        return self._shared_all or rel in self._shared

    def _inspect(self, text: str, path: Path, *, claude_only: bool, shared: bool) -> list[Finding]:
        findings = [*find_invisible(text), *find_secrets(text)]
        if shared:
            findings.extend(find_personal(text))
        if path.suffix.lower() in (".md", ".mdc") and not claude_only:
            comments = find_html_comments(text)
            if comments:
                findings.append(
                    Finding(
                        comments[0].line,
                        "hidden-comment",
                        f"{len(comments)} HTML comment(s): hidden when rendered, read by agents",
                        INFO,
                    )
                )
        return findings

    def _follow_imports(
        self, entry: LoadedFile, text: str, agents: tuple[str, ...], depth: int
    ) -> None:
        base = entry.path.parent
        for line, raw in find_imports(text):
            try:
                candidate = Path(raw).expanduser() if raw.startswith("~") else base / raw
            except RuntimeError:  # ~name for a user that does not exist
                candidate = base / raw
            target = _safe_resolve(candidate)
            if target is None:
                _note(entry, Finding(line, "import", "import target not found", WARNING))
                continue
            rel = self._relative_to_root(target)
            if rel is not None and self.project.is_offdesk(rel):
                _note(entry, Finding(line, "import", f"imports an off-desk path ({rel})", ERROR))
                continue
            if not target.is_file():
                _note(entry, Finding(line, "import", "import target not found", WARNING))
                continue
            note = "" if rel is not None else "outside the project"
            self._add(
                target,
                "import",
                agents,
                registry.always,
                imported_by=entry.display,
                when=entry.when,
                note=note,
                depth=depth + 1,
            )

    def _relative_to_root(self, path: Path) -> str | None:
        try:
            return path.relative_to(self.project.root.resolve()).as_posix()
        except ValueError:
            return None

    def _add_memory(self) -> None:
        name = claude_project_dir_name(self.project.root)
        path = self.home / ".claude" / "projects" / name / "memory" / "MEMORY.md"
        if not path.is_file():
            return
        text, _ = read_text(path, self.project.config.max_bytes)
        if text is None:
            return
        head = "".join(text.splitlines(keepends=True)[:MEMORY_MAX_LINES])
        head = head.encode("utf-8")[:MEMORY_MAX_BYTES].decode("utf-8", errors="ignore")
        self._add(
            path,
            "memory",
            ("claude",),
            registry.always,
            text=head,
            note="memory index: first 200 lines or 25 KB",
        )

    def _add_skills(self, directory: Path, scope: str) -> None:
        if not directory.is_dir():
            return
        for skill in sorted(directory.glob("*/SKILL.md")):
            text, _ = read_text(skill, self.project.config.max_bytes)
            if text is None:
                continue
            meta, body = frontmatter.split(text)
            listing = (
                " ".join(
                    frontmatter.as_text(meta.get(key))
                    for key in ("name", "description", "when_to_use")
                ).strip()
                or skill.parent.name
            )
            self._add(
                skill,
                "skill",
                ("claude",),
                registry.always,
                text=listing,
                note=f"description only; body ~{estimate_tokens(body):,} tokens on use",
            )

    def _add_subagents(self, directory: Path, scope: str) -> None:
        if not directory.is_dir():
            return
        for agent_file in sorted(directory.glob("*.md")):
            text, _ = read_text(agent_file, self.project.config.max_bytes)
            if text is None:
                continue
            meta, _ = frontmatter.split(text)
            listing = " ".join(
                frontmatter.as_text(meta.get(key)) for key in ("name", "description")
            ).strip()
            if not listing:
                continue
            self._add(
                agent_file,
                "subagent",
                ("claude",),
                registry.always,
                text=listing,
                note="description only",
            )

    def _read_mcp(self) -> None:
        for rel in (".mcp.json", ".cursor/mcp.json", ".vscode/mcp.json", ".gemini/settings.json"):
            path = self.project.root / rel
            if not path.is_file():
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                continue
            if not isinstance(data, dict):
                continue
            servers = data.get("mcpServers") or data.get("servers") or {}
            if isinstance(servers, dict) and servers:
                self.report.mcp_servers[rel] = sorted(servers)

    def _scan_all(self) -> None:
        loaded = {_safe_resolve(f.path) for f in self.report.files}
        for rel in self.project.files(include_offdesk=True):
            path = self.project.root / rel
            if _safe_resolve(path) in loaded:
                continue
            text, _ = read_text(path, self.project.config.max_bytes)
            if text is None:
                continue
            self.report.scanned_all += 1
            for finding in (*find_invisible(text), *find_secrets(text), *find_personal(text)):
                self.report.project_findings.append((rel, finding))


def audit(
    project: Project,
    *,
    terms: TermList | None = None,
    include_home: bool = True,
    home: Path | None = None,
    scan_all: bool = False,
) -> AuditReport:
    auditor = Auditor(project, home=home, include_home=include_home, terms=terms)
    return auditor.run(scan_all=scan_all)


SEVERITY_ORDER = {ERROR: 0, WARNING: 1, INFO: 2}
