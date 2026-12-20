"""Detectors for content that does not belong on an agent's desk.

Every detector returns positions and kinds, never the offending text: an agent may run these
checks, and printing a secret or a hidden instruction would put it into the agent's context.
All detectors run in time linear in the size of the text (plus a logarithmic line lookup).
"""

from __future__ import annotations

import bisect
import re
import unicodedata
from dataclasses import dataclass

ERROR = "error"
WARNING = "warning"
INFO = "info"


@dataclass(frozen=True)
class Finding:
    line: int
    kind: str
    message: str
    severity: str


class LineIndex:
    """Map character offsets to 1-based line numbers."""

    def __init__(self, text: str) -> None:
        self._starts = [i + 1 for i, ch in enumerate(text) if ch == "\n"]

    def line(self, pos: int) -> int:
        return bisect.bisect_right(self._starts, pos) + 1


# Invisible or direction-changing characters. U+FE0E/U+FE0F (emoji presentation) are omitted
# because they are common in ordinary text.
_INVISIBLE: list[tuple[int, int, str]] = [
    (0x00AD, 0x00AD, "soft hyphen"),
    (0x034F, 0x034F, "combining grapheme joiner"),
    (0x061C, 0x061C, "bidirectional mark"),
    (0x115F, 0x1160, "Hangul filler"),
    (0x17B4, 0x17B5, "invisible Khmer vowel"),
    (0x180B, 0x180F, "Mongolian format character"),
    (0x200B, 0x200B, "zero-width space"),
    (0x200C, 0x200D, "zero-width joiner"),
    (0x200E, 0x200F, "bidirectional mark"),
    (0x202A, 0x202E, "bidirectional override"),
    (0x2060, 0x2064, "invisible operator"),
    (0x2066, 0x2069, "bidirectional isolate"),
    (0x206A, 0x206F, "deprecated format character"),
    (0x3164, 0x3164, "Hangul filler"),
    (0xFE00, 0xFE0D, "variation selector"),
    (0xFEFF, 0xFEFF, "zero-width no-break space"),
    (0xFFA0, 0xFFA0, "Hangul filler"),
    (0xFFF9, 0xFFFB, "interlinear annotation"),
    (0x1BCA0, 0x1BCA3, "shorthand format control"),
    (0x1D173, 0x1D17A, "musical format character"),
    (0xE0000, 0xE007F, "tag character"),
    (0xE0100, 0xE01EF, "variation selector"),
]
_INVISIBLE_RE = re.compile(
    "[" + "".join(f"\\U{lo:08x}-\\U{hi:08x}" for lo, hi, _ in _INVISIBLE) + "]+"
)
_BLACK_FLAG = 0x1F3F4  # emoji flags of subdivisions use tag characters after U+1F3F4
_PRESENTATION = (0xFE0E, 0xFE0F)
_MAX_LISTED_CODE_POINTS = 3  # longer runs are summarized, so hidden text cannot be read back


def _invisible_name(cp: int) -> str:
    for lo, hi, name in _INVISIBLE:
        if lo <= cp <= hi:
            return name
    return "invisible character"


def _is_visible_neighbor(ch: str) -> bool:
    """True for letters outside ASCII and for symbols such as emoji (legitimate joiner use)."""
    if not ch:
        return False
    cat = unicodedata.category(ch)
    return (ord(ch) > 0x7F and cat.startswith("L")) or cat == "So" or ord(ch) >= 0x1F000


def _neighbor_before(text: str, start: int) -> str:
    """The character before ``start``, skipping combining marks and presentation selectors."""
    i = start - 1
    while i >= 0 and (
        ord(text[i]) in _PRESENTATION or unicodedata.category(text[i]) in ("Mn", "Mc", "Me")
    ):
        i -= 1
    return text[i] if i >= 0 else ""


def _suspicious_runs(text: str) -> list[tuple[int, int]]:
    """``(start, end)`` of each run of invisible characters that has no ordinary use."""
    runs: list[tuple[int, int]] = []
    for match in _INVISIBLE_RE.finditer(text):
        start, end = match.span()
        run = match.group(0)
        after = text[end] if end < len(text) else ""
        if ord(run[0]) == 0xFEFF and start == 0 and len(run) == 1:
            continue  # byte order mark at the start of a file
        if all(ord(c) in (0x200C, 0x200D) for c in run) and (
            _is_visible_neighbor(_neighbor_before(text, start)) and _is_visible_neighbor(after)
        ):
            continue  # joiners inside emoji sequences or non-Latin scripts
        if (
            all(0xE0000 <= ord(c) <= 0xE007F for c in run)
            and start
            and ord(text[start - 1]) == (_BLACK_FLAG)
        ):
            continue  # subdivision flag emoji
        runs.append((start, end))
    return runs


def find_invisible(text: str) -> list[Finding]:
    """Invisible and bidirectional control characters, grouped into runs."""
    findings: list[Finding] = []
    runs = _suspicious_runs(text)
    if not runs:
        return findings
    index = LineIndex(text)
    for start, end in runs:
        run = text[start:end]
        tags = sum(1 for c in run if 0xE0020 <= ord(c) <= 0xE007E)
        distinct = list(dict.fromkeys(run))
        names = "; ".join(sorted({_invisible_name(ord(c)) for c in distinct}))
        plural = "s" if len(run) > 1 else ""
        if tags >= 2:
            message = f"hidden tag sequence of {len(run)} characters (can encode hidden text)"
        elif len(distinct) > _MAX_LISTED_CODE_POINTS:
            message = f"{len(run)} invisible characters ({names}; can encode hidden text)"
        else:
            label = ", ".join(f"U+{ord(c):04X}" for c in distinct)
            message = f"{len(run)} invisible character{plural} ({names}: {label})"
        findings.append(Finding(index.line(start), "invisible", message, ERROR))
    return findings


def strip_invisible(text: str) -> tuple[str, int]:
    """Remove the runs that :func:`find_invisible` reports; return the text and the count."""
    runs = _suspicious_runs(text)
    if not runs:
        return text, 0
    parts: list[str] = []
    last = 0
    for start, end in runs:
        parts.append(text[last:start])
        last = end
    parts.append(text[last:])
    return "".join(parts), sum(end - start for start, end in runs)


_SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private key", re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----")),
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("GitHub token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{40,}\b")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{20,}")),
    ("OpenAI API key", re.compile(r"\bsk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_\-]{32,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("Slack token", re.compile(r"\bxox[abposr]-[A-Za-z0-9\-]{10,}")),
    ("Stripe secret key", re.compile(r"\b[rs]k_live_[0-9A-Za-z]{24,}\b")),
    ("Hugging Face token", re.compile(r"\bhf_[A-Za-z0-9]{34,}\b")),
    ("npm token", re.compile(r"\bnpm_[A-Za-z0-9]{36}\b")),
    (
        "JSON web token",
        re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    ),
    (
        "credential assignment",
        re.compile(
            r"(?i)\b(?:api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token|password|passwd)"
            r"\s*[:=]\s*['\"][^'\"\s$<>{}]{12,}['\"]"
        ),
    ),
]  # fmt: skip


def find_secrets(text: str) -> list[Finding]:
    """Likely credentials (reported by kind and line, never by value)."""
    findings: list[Finding] = []
    spans: list[tuple[int, int]] = []
    index: LineIndex | None = None
    for kind, pattern in _SECRET_PATTERNS:
        for match in pattern.finditer(text):
            if any(s <= match.start() < e for s, e in spans):
                continue
            spans.append(match.span())
            index = index or LineIndex(text)
            findings.append(Finding(index.line(match.start()), "secret", f"possible {kind}", ERROR))
    findings.sort(key=lambda f: f.line)
    return findings


_GENERIC_USERS = frozenset(
    {
        "user", "username", "you", "yourname", "your-name", "your_name", "me", "name", "runner",
        "ubuntu", "admin", "example", "john", "jane", "jdoe", "foo", "bar", "alice", "bob",
        "shared", "public", "default", "guest", "dev", "developer", "vscode", "node", "app",
    }
)  # fmt: skip
_HOME_RE = re.compile(r"(?:/Users/|/home/|[A-Za-z]:\\Users\\|[A-Za-z]:/Users/)([A-Za-z0-9._\-]+)")
_EMAIL_RE = re.compile(
    r"(?<![\\\w.%+\-])[A-Za-z0-9._%+\-]+@([A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.([A-Za-z]{2,}))\b"
)
# Top-level domains that are far more often file extensions (``user@notes.md`` in code or docs).
_FILE_TLDS = frozenset(
    {
        "md", "mdc", "py", "txt", "json", "yaml", "yml", "toml", "js", "ts", "sh", "cfg", "ini",
        "lock", "png", "jpg", "pdf", "csv", "rs", "go", "rb", "java", "html", "css", "xml", "tex",
    }
)  # fmt: skip
_EMAIL_IGNORED_DOMAINS = re.compile(
    r"(?:^|\.)(?:example\.(?:com|org|net)|example|test|invalid|localhost|"
    r"users\.noreply\.github\.com|noreply\.github\.com)$",
    re.IGNORECASE,
)
_URL_LOOKBACK = 256


def _in_url(text: str, pos: int) -> bool:
    """True if ``pos`` sits inside a URL (``scheme://`` earlier in the same token)."""
    start = pos
    limit = max(0, pos - _URL_LOOKBACK)
    while start > limit and not text[start - 1].isspace() and text[start - 1] not in "(<[\"'`":
        start -= 1
    return "://" in text[start:pos]


def find_personal(text: str) -> list[Finding]:
    """Home-directory paths with a real-looking user name, and e-mail addresses."""
    findings: list[Finding] = []
    index: LineIndex | None = None
    for match in _HOME_RE.finditer(text):
        user = match.group(1)
        if user.lower() in _GENERIC_USERS or user.startswith(("<", "$", "{", "%")):
            continue
        if _in_url(text, match.start()):
            continue  # part of a URL such as https://host/users/...
        index = index or LineIndex(text)
        findings.append(
            Finding(index.line(match.start()), "personal", "home-directory path with a user name",
                    WARNING)
        )  # fmt: skip
    for match in _EMAIL_RE.finditer(text):
        local = match.group(0).split("@", 1)[0].lower()
        if match.group(2).lower() in _FILE_TLDS or _EMAIL_IGNORED_DOMAINS.search(match.group(1)):
            continue
        if local in {"noreply", "no-reply", "git"}:
            continue
        index = index or LineIndex(text)
        findings.append(Finding(index.line(match.start()), "personal", "e-mail address", WARNING))
    findings.sort(key=lambda f: f.line)
    return findings


_FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


def mask_fences(text: str) -> str:
    """Replace the content of fenced code blocks with blank lines (line count unchanged).

    A fence opens with three or more backticks or tildes and closes with at least as many of
    the same character, as in CommonMark; an unclosed fence runs to the end of the text.
    """
    out: list[str] = []
    fence: str | None = None
    for line in text.splitlines(keepends=True):
        match = _FENCE_OPEN_RE.match(line)
        if fence is None:
            if match:
                fence = match.group(1)
                out.append("\n" if line.endswith("\n") else "")
            else:
                out.append(line)
            continue
        stripped = line.strip()
        closes = match and stripped == stripped[0] * len(stripped) and stripped[0] == fence[0]
        if closes and len(stripped) >= len(fence):
            fence = None
        out.append("\n" if line.endswith("\n") else "")
    return "".join(out)


def find_html_comments(text: str) -> list[Finding]:
    """HTML comments outside code fences: hidden when rendered, but read by most agents."""
    masked = mask_fences(text)
    findings: list[Finding] = []
    index: LineIndex | None = None
    pos = 0
    while True:
        start = masked.find("<!--", pos)
        if start < 0:
            break
        end = masked.find("-->", start + 4)
        index = index or LineIndex(masked)
        findings.append(
            Finding(index.line(start), "hidden-comment", "HTML comment: invisible when rendered",
                    INFO)
        )  # fmt: skip
        if end < 0:
            break
        pos = end + 3
    return findings
