"""A small reader for the YAML front matter of instruction, rule and skill files.

Only the subset these files use is supported: ``key: value`` pairs, quoted strings, inline
lists (``[a, b]``), block lists (``- item``) and folded or literal block scalars (``>``, ``|``).
Anything else is kept as a raw string. This avoids a YAML dependency.
"""

from __future__ import annotations

import re

_KEY_RE = re.compile(r"^([A-Za-z0-9_\-]+)\s*:\s*(.*)$")


def split(text: str) -> tuple[dict[str, str | list[str]], str]:
    """Return ``(front_matter, body)``; front matter is empty if the file has none."""
    if not text.startswith("---"):
        return {}, text
    lines = text.splitlines(keepends=True)
    if lines[0].strip() != "---":
        return {}, text
    for i in range(1, len(lines)):
        if lines[i].strip() in ("---", "..."):
            return parse("".join(lines[1:i])), "".join(lines[i + 1 :])
    return {}, text


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def _inline_list(value: str) -> list[str]:
    inner = value.strip()[1:-1]
    return [_unquote(v) for v in inner.split(",") if v.strip()]


def parse(block: str) -> dict[str, str | list[str]]:
    data: dict[str, str | list[str]] = {}
    lines = block.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        match = _KEY_RE.match(line)
        if not match or line[:1].isspace():
            i += 1
            continue
        key, value = match.group(1), match.group(2).strip()
        i += 1
        if value in ("|", ">", "|-", ">-", "|+", ">+"):
            chunk: list[str] = []
            while i < len(lines) and (not lines[i].strip() or lines[i][:1].isspace()):
                chunk.append(lines[i].strip())
                i += 1
            joiner = "\n" if value.startswith("|") else " "
            data[key] = joiner.join(chunk).strip()
        elif value == "":
            items: list[str] = []
            while i < len(lines) and lines[i].lstrip().startswith("- "):
                items.append(_unquote(lines[i].lstrip()[2:]))
                i += 1
            data[key] = items if items else ""
        elif value.startswith("[") and value.endswith("]"):
            data[key] = _inline_list(value)
        else:
            data[key] = _unquote(value)
    return data


def as_text(value: str | list[str] | None) -> str:
    if value is None:
        return ""
    return ", ".join(value) if isinstance(value, list) else value


def is_true(value: str | list[str] | None) -> bool:
    return isinstance(value, str) and value.strip().lower() in ("true", "yes", "on", "1")
