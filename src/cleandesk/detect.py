"""Detectors for content that does not belong on an agent's desk.

Every detector returns positions and kinds, never the offending text: an agent may run these
checks, and printing a secret or a hidden instruction would put it into the agent's context.
"""

from __future__ import annotations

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
    "[" + "".join(f"\\U{lo:08x}-\\U{hi:08x}" for lo, hi, _ in _INVISIBLE) + "]"
)
_BLACK_FLAG = 0x1F3F4  # emoji flags of subdivisions use tag characters after U+1F3F4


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


def _suspicious_runs(text: str) -> list[tuple[int, int]]:
    """``(start, end)`` of each run of invisible characters that has no ordinary use."""
    runs: list[tuple[int, int]] = []
    pos = 0
    for match in _INVISIBLE_RE.finditer(text):
        start = match.start()
        if start < pos:
            continue
        end = start
        while end < len(text) and _INVISIBLE_RE.match(text, end):
            end += 1
        pos = end
        run = text[start:end]
        before = text[start - 1] if start else ""
        after = text[end] if end < len(text) else ""
        if ord(run[0]) == 0xFEFF and start == 0 and len(run) == 1:
            continue  # byte order mark at the start of a file
        if all(ord(c) in (0x200C, 0x200D) for c in run) and (
            _is_visible_neighbor(before) and _is_visible_neighbor(after)
        ):
            continue  # joiners inside emoji sequences or non-Latin scripts
        if all(0xE0000 <= ord(c) <= 0xE007F for c in run) and before and ord(before) == _BLACK_FLAG:
            continue  # subdivision flag emoji
        runs.append((start, end))
    return runs


def find_invisible(text: str) -> list[Finding]:
    """Invisible and bidirectional control characters, grouped into runs."""
    findings: list[Finding] = []
    for start, end in _suspicious_runs(text):
        run = text[start:end]
        line = text.count("\n", 0, start) + 1
        tags = sum(1 for c in run if 0xE0020 <= ord(c) <= 0xE007E)
        if tags >= 2:
            message = f"hidden tag sequence of {len(run)} characters (can encode hidden text)"
        else:
            names = sorted({_invisible_name(ord(c)) for c in run})
            label = ", ".join(f"U+{ord(c):04X}" for c in dict.fromkeys(run))
            plural = "s" if len(run) > 1 else ""
            message = f"{len(run)} invisible character{plural} ({'; '.join(names)}: {label})"
        findings.append(Finding(line, "invisible", message, ERROR))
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
    ("private key", re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----")),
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
    seen: set[tuple[int, int]] = set()
    for kind, pattern in _SECRET_PATTERNS:
        for match in pattern.finditer(text):
            span = (match.start(), match.end())
            if any(s <= span[0] < e for s, e in seen):
                continue
            seen.add(span)
            line = text.count("\n", 0, match.start()) + 1
            findings.append(Finding(line, "secret", f"possible {kind}", ERROR))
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


def _token_before(text: str, pos: int) -> str:
    """The run of non-space characters that ends at ``pos``."""
    start = pos
    while start > 0 and not text[start - 1].isspace() and text[start - 1] not in "(<[\"'`":
        start -= 1
    return text[start:pos]


def find_personal(text: str) -> list[Finding]:
    """Home-directory paths with a real-looking user name, and e-mail addresses."""
    findings: list[Finding] = []
    for match in _HOME_RE.finditer(text):
        user = match.group(1)
        if user.lower() in _GENERIC_USERS or user.startswith(("<", "$", "{", "%")):
            continue
        if "://" in _token_before(text, match.start()):
            continue  # part of a URL such as https://host/users/...
        line = text.count("\n", 0, match.start()) + 1
        findings.append(Finding(line, "personal", "home-directory path with a user name", WARNING))
    for match in _EMAIL_RE.finditer(text):
        local = match.group(0).split("@", 1)[0].lower()
        if match.group(2).lower() in _FILE_TLDS or _EMAIL_IGNORED_DOMAINS.search(match.group(1)):
            continue
        if local in {"noreply", "no-reply", "git"}:
            continue
        line = text.count("\n", 0, match.start()) + 1
        findings.append(Finding(line, "personal", "e-mail address", WARNING))
    findings.sort(key=lambda f: f.line)
    return findings


_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_FENCE_RE = re.compile(r"^(?:```|~~~).*?^(?:```|~~~)[ \t]*$", re.DOTALL | re.MULTILINE)


def find_html_comments(text: str) -> list[Finding]:
    """HTML comments outside code fences: hidden when rendered, but read by most agents."""
    masked = _FENCE_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    findings: list[Finding] = []
    for match in _HTML_COMMENT_RE.finditer(masked):
        line = masked.count("\n", 0, match.start()) + 1
        findings.append(
            Finding(line, "hidden-comment", "HTML comment: invisible when rendered", INFO)
        )
    return findings
