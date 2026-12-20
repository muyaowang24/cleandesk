"""Term lists and counts-only scanning.

A term list is a text file with one regular expression per line; blank lines and lines starting
with ``#`` are ignored. The list itself is sensitive, so nothing here ever returns or prints a
term or a matched string: results refer to a term by its line number in the list ("term L7").
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from cleandesk.detect import LineIndex
from cleandesk.project import Project, read_text

ENV_TERMS = "CLEANDESK_TERMS"  # the list itself, one term per line (for CI secrets)
ENV_TERMS_FILE = "CLEANDESK_TERMS_FILE"
DEFAULT_TERMS_FILE = "restricted/terms.txt"


class TermListError(ValueError):
    """Raised for a missing or invalid term list. Messages never contain a term."""


@dataclass(frozen=True)
class Term:
    line: int
    regex: re.Pattern[str]

    @property
    def label(self) -> str:
        return f"term L{self.line}"


@dataclass(frozen=True)
class TermList:
    terms: tuple[Term, ...]
    source: str

    def __len__(self) -> int:
        return len(self.terms)


def parse_terms(
    text: str, source: str, *, ignore_case: bool = True, fixed: bool = False
) -> TermList:
    """Compile a term list; raise TermListError (with a line number only) on bad lines."""
    flags = re.IGNORECASE if ignore_case else 0
    terms: list[Term] = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        try:
            regex = re.compile(re.escape(line) if fixed else line, flags)
        except re.error as exc:
            where = f" at position {exc.pos}" if exc.pos is not None else ""
            raise TermListError(
                f"{source} line {lineno}: invalid regular expression{where}"
            ) from None
        if regex.search(""):
            raise TermListError(f"{source} line {lineno}: pattern matches the empty string")
        terms.append(Term(lineno, regex))
    return TermList(tuple(terms), source)


def resolve_terms_source(project: Project, explicit: str | None) -> tuple[str, str] | None:
    """Find the term list: --terms, $CLEANDESK_TERMS, $CLEANDESK_TERMS_FILE, config, default.

    Returns ``(text, source_label)`` or None when no list is configured.
    """
    if explicit:
        return _read_list(Path(explicit), explicit)
    inline = os.environ.get(ENV_TERMS)
    if inline:
        return inline, f"${ENV_TERMS}"
    env_file = os.environ.get(ENV_TERMS_FILE)
    if env_file:
        return _read_list(Path(env_file), f"${ENV_TERMS_FILE}")
    if project.config.terms:
        return _read_list(project.root / project.config.terms, project.config.terms)
    default = project.root / DEFAULT_TERMS_FILE
    if default.is_file():
        return _read_list(default, DEFAULT_TERMS_FILE)
    for name in project.offdesk_dirs():
        candidate = project.root / name / "terms.txt"
        if candidate.is_file():
            return _read_list(candidate, f"{name}/terms.txt")
    return None


def _read_list(path: Path, label: str) -> tuple[str, str]:
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace"), label
    except OSError as exc:
        raise TermListError(f"cannot read term list {label}: {exc.strerror}") from None


def load_terms(
    project: Project, explicit: str | None = None, *, ignore_case: bool = True, fixed: bool = False
) -> TermList | None:
    found = resolve_terms_source(project, explicit)
    if found is None:
        return None
    text, label = found
    return parse_terms(text, label, ignore_case=ignore_case, fixed=fixed)


def count_hits(text: str, terms: TermList) -> dict[int, int]:
    """Map term line -> number of matches in ``text`` (terms without matches are omitted)."""
    counts: dict[int, int] = {}
    for term in terms.terms:
        n = sum(1 for _ in term.regex.finditer(text))
        if n:
            counts[term.line] = n
    return counts


def mask_terms(text: str, terms: TermList) -> str:
    """Replace every match in ``text`` (for example a file name) with its term label ``[L3]``."""
    for term in terms.terms:
        text = term.regex.sub(f"[L{term.line}]", text)
    return text


def hit_lines(text: str, terms: TermList) -> list[int]:
    """Line numbers (1-based) of ``text`` that contain at least one match."""
    index = LineIndex(text)
    found: set[int] = set()
    for term in terms.terms:
        for match in term.regex.finditer(text):
            found.add(index.line(match.start()))
    return sorted(found)


@dataclass
class FileHits:
    path: str
    content: dict[int, int] = field(default_factory=dict)
    name: dict[int, int] = field(default_factory=dict)
    lines: list[int] = field(default_factory=list)

    @property
    def total(self) -> int:
        return sum(self.content.values()) + sum(self.name.values())


@dataclass
class ScanResult:
    terms: TermList
    files_scanned: int = 0
    hits: list[FileHits] = field(default_factory=list)
    skipped: dict[str, int] = field(default_factory=dict)

    @property
    def total(self) -> int:
        return sum(h.total for h in self.hits)

    def by_term(self) -> dict[int, tuple[int, int]]:
        """Map term line -> (hits, files)."""
        out: dict[int, tuple[int, int]] = {}
        for fh in self.hits:
            for line in {*fh.content, *fh.name}:
                n = fh.content.get(line, 0) + fh.name.get(line, 0)
                hits, files = out.get(line, (0, 0))
                out[line] = (hits + n, files + 1)
        return dict(sorted(out.items()))


def scan(
    project: Project,
    terms: TermList,
    paths: Iterable[str],
    *,
    with_lines: bool = False,
) -> ScanResult:
    """Count term hits in the content and the names of ``paths`` (relative to the root)."""
    result = ScanResult(terms=terms)
    for rel in paths:
        result.files_scanned += 1
        fh = FileHits(path=rel, name=count_hits(rel, terms))
        text, reason = read_text(project.root / rel, project.config.max_bytes)
        if text is None:
            result.skipped[reason or "skipped"] = result.skipped.get(reason or "skipped", 0) + 1
        else:
            fh.content = count_hits(text, terms)
            if with_lines and fh.content:
                fh.lines = hit_lines(text, terms)
        if fh.total:
            result.hits.append(fh)
    result.hits.sort(key=lambda h: (-h.total, h.path))
    return result
