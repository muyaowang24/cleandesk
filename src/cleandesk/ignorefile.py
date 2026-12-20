"""Gitignore-style pattern matching.

Implements the gitignore rules that agent ignore files rely on: comments, negation, anchoring,
directory-only patterns, ``*``, ``?``, ``[...]`` and ``**``. A path is ignored when it, or any of
its parent directories, is ignored, so a file cannot be re-included below an ignored directory.
Paths are matched relative to the directory that holds the ignore file, with ``/`` as separator.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Pattern:
    """One parsed line of an ignore file."""

    text: str
    negated: bool
    dir_only: bool
    anchored: bool
    regex: re.Pattern[str]

    def matches(self, path: str, is_dir: bool) -> bool:
        if self.dir_only and not is_dir:
            return False
        return self.regex.fullmatch(path) is not None


def _translate_class(body: str) -> str:
    """Translate the inside of a ``[...]`` bracket expression to a regex class body."""
    out: list[str] = []
    i = 0
    while i < len(body):
        ch = body[i]
        if ch == "\\" and i + 1 < len(body):
            out.append(re.escape(body[i + 1]))
            i += 2
            continue
        out.append("-" if ch == "-" else re.escape(ch))
        i += 1
    return "".join(out)


def _translate(pat: str) -> str:
    """Translate a gitignore glob (no leading ``!``/``/``, no trailing ``/``) to a regex."""
    out: list[str] = []
    i, n = 0, len(pat)
    while i < n:
        ch = pat[i]
        if ch == "*":
            j = i
            while j < n and pat[j] == "*":
                j += 1
            if j - i >= 2 and (i == 0 or pat[i - 1] == "/") and (j == n or pat[j] == "/"):
                if j == n:
                    out.append(".*")  # trailing "**": everything below
                else:
                    out.append("(?:.*/)?")  # "**/": zero or more directories
                    j += 1
            else:
                out.append("[^/]*")
            i = j
        elif ch == "?":
            out.append("[^/]")
            i += 1
        elif ch == "[":
            j = i + 1
            if j < n and pat[j] in "!^":
                j += 1
            if j < n and pat[j] == "]":
                j += 1
            while j < n and pat[j] != "]":
                j += 1
            if j >= n:  # no closing bracket: a literal "["
                out.append(re.escape(ch))
                i += 1
                continue
            body = pat[i + 1 : j]
            if body[:1] in ("!", "^"):
                out.append("[^/" + _translate_class(body[1:]) + "]")
            else:
                out.append("(?!/)[" + _translate_class(body) + "]")
            i = j + 1
        elif ch == "\\" and i + 1 < n:
            out.append(re.escape(pat[i + 1]))
            i += 2
        else:
            out.append(re.escape(ch))
            i += 1
    return "".join(out)


def _strip_trailing_spaces(line: str) -> str:
    """Remove trailing spaces unless they are escaped with a backslash."""
    end = len(line)
    while end > 0 and line[end - 1] == " ":
        backslashes = 0
        k = end - 2
        while k >= 0 and line[k] == "\\":
            backslashes += 1
            k -= 1
        if backslashes % 2 == 1:
            break
        end -= 1
    return line[:end]


def parse_line(line: str) -> Pattern | None:
    """Parse one ignore-file line; return None for blank lines and comments."""
    line = line.rstrip("\r\n")
    if not line or line.startswith("#"):
        return None
    text = _strip_trailing_spaces(line)
    if not text:
        return None
    negated = False
    if text.startswith("!"):
        negated = True
        text = text[1:]
    elif text.startswith(("\\!", "\\#")):
        text = text[1:]
    dir_only = text.endswith("/")
    if dir_only:
        text = text[:-1]
    anchored = "/" in text
    text = text.removeprefix("/")
    if not text:
        return None
    body = _translate(text)
    regex = body if anchored else "(?:.*/)?" + body
    try:
        compiled = re.compile(regex, re.DOTALL)
    except re.error:  # for example a reversed range such as [z-a]: match the text literally
        literal = re.escape(text)
        compiled = re.compile(literal if anchored else "(?:.*/)?" + literal, re.DOTALL)
    return Pattern(
        text=line.strip(),
        negated=negated,
        dir_only=dir_only,
        anchored=anchored,
        regex=compiled,
    )


def normalize(path: str) -> str:
    """Normalize a relative path: forward slashes, no leading ``./`` or trailing ``/``."""
    p = path.replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    p = re.sub(r"/+", "/", p)
    return p.strip("/")


def read_lines(path: Path) -> list[str]:
    """Lines of a text file, tolerating a byte order mark and invalid UTF-8."""
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        return []


class IgnoreSpec:
    """An ordered list of gitignore patterns; the last matching pattern decides."""

    def __init__(self, patterns: Iterable[Pattern] = ()) -> None:
        self.patterns: list[Pattern] = list(patterns)

    @classmethod
    def from_lines(cls, lines: Iterable[str]) -> IgnoreSpec:
        return cls(p for p in (parse_line(line) for line in lines) if p is not None)

    @classmethod
    def from_file(cls, path: Path) -> IgnoreSpec:
        if not path.is_file():
            return cls()
        return cls.from_lines(read_lines(path))

    def __bool__(self) -> bool:
        return bool(self.patterns)

    def __add__(self, other: IgnoreSpec) -> IgnoreSpec:
        return IgnoreSpec([*self.patterns, *other.patterns])

    def _decide(self, path: str, is_dir: bool) -> bool | None:
        result: bool | None = None
        for pattern in self.patterns:
            if pattern.matches(path, is_dir):
                result = not pattern.negated
        return result

    def match(self, path: str, is_dir: bool = False) -> bool:
        """Return True if ``path`` (relative, ``/``-separated) is ignored."""
        path = normalize(path)
        if not path or not self.patterns:
            return False
        parts = path.split("/")
        for i in range(1, len(parts)):
            if self._decide("/".join(parts[:i]), True):
                return True
        return bool(self._decide(path, is_dir))
