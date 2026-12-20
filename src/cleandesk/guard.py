#!/usr/bin/env python3
"""Claude Code PreToolUse hook: keep the agent away from off-desk paths.

Reads the hook input (JSON) on stdin and prints a permission decision:

* a file tool (Read, Edit, Write, NotebookEdit, Grep, Glob) or a shell command that names a
  path listed in ``.agentignore`` -> "ask", so the user decides in this session;
* a recursive search over the project that would also search off-desk directories -> "deny",
  with a reason that tells the agent how to exclude them.

This is a guard rail for an honest agent, not a security boundary. Settings:
``CLEANDESK_GUARD=ask`` (default), ``deny`` (block instead of asking) or ``off``.

This file must stay self-contained (standard library only): the Claude Code plugin ships a copy
at plugins/cleandesk/hooks/guard.py, and a test checks that both copies are identical.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
from pathlib import Path
from typing import Any

AGENTIGNORE = ".agentignore"
DEFAULT_PATTERNS = ["restricted/"]
FILE_TOOLS = {
    "Read": ("file_path",),
    "Edit": ("file_path",),
    "MultiEdit": ("file_path",),
    "Write": ("file_path",),
    "NotebookEdit": ("notebook_path",),
    "NotebookRead": ("notebook_path",),
    "Grep": ("path",),
    "Glob": ("path",),
    "LS": ("path",),
}
SEARCH_COMMANDS = {"grep", "egrep", "fgrep", "rg", "ag", "ack", "git"}


# A compact copy of the gitignore matcher in cleandesk.ignorefile (kept in sync by tests).
def _translate(pat: str) -> str:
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
                    out.append(".*")
                else:
                    out.append("(?:.*/)?")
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
            if j >= n:
                out.append(re.escape(ch))
                i += 1
                continue
            body = pat[i + 1 : j]
            neg = body[:1] in ("!", "^")
            if neg:
                body = body[1:]
            cls = "".join("-" if c == "-" else re.escape(c) for c in body)
            out.append(("[^/" + cls + "]") if neg else ("(?!/)[" + cls + "]"))
            i = j + 1
        elif ch == "\\" and i + 1 < n:
            out.append(re.escape(pat[i + 1]))
            i += 2
        else:
            out.append(re.escape(ch))
            i += 1
    return "".join(out)


def compile_patterns(lines: list[str]) -> list[tuple[re.Pattern[str], bool, bool]]:
    """Return ``(regex, negated, dir_only)`` for each pattern line."""
    compiled = []
    for raw in lines:
        line = raw.rstrip("\r\n")
        if not line.strip() or line.startswith("#"):
            continue
        text = line.rstrip(" ")
        negated = text.startswith("!")
        if negated or text.startswith(("\\!", "\\#")):
            text = text[1:]
        dir_only = text.endswith("/")
        text = text.rstrip("/")
        anchored = "/" in text
        text = text.lstrip("/")
        if not text:
            continue
        body = _translate(text)
        regex = re.compile(body if anchored else "(?:.*/)?" + body, re.DOTALL)
        compiled.append((regex, negated, dir_only))
    return compiled


def is_offdesk(patterns: list[tuple[re.Pattern[str], bool, bool]], rel: str, is_dir: bool) -> bool:
    rel = rel.replace("\\", "/").strip("/")
    if not rel or rel == "." or rel.startswith("../"):
        return False

    def decide(path: str, directory: bool) -> bool | None:
        result = None
        for regex, negated, dir_only in patterns:
            if dir_only and not directory:
                continue
            if regex.fullmatch(path):
                result = not negated
        return result

    parts = rel.split("/")
    for k in range(1, len(parts)):
        if decide("/".join(parts[:k]), True):
            return True
    return bool(decide(rel, is_dir))


def load_patterns(root: Path) -> list[str]:
    path = root / AGENTIGNORE
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return list(DEFAULT_PATTERNS)


def offdesk_dirs(lines: list[str]) -> list[str]:
    """Plain directory names from the patterns (``restricted/`` -> ``restricted``)."""
    names = []
    for line in lines:
        text = line.strip()
        if not text or text.startswith(("#", "!")) or any(c in text for c in "*?["):
            continue
        name = text.strip("/")
        if "/" not in name and text.endswith("/"):
            names.append(name)
    return names


def relative(root: Path, cwd: Path, value: str) -> str | None:
    """Path relative to the project root, or None if it lies outside."""
    raw = os.path.expanduser(value)
    path = Path(raw) if os.path.isabs(raw) else cwd / raw
    try:
        rel = os.path.relpath(os.path.normpath(path), root)
    except ValueError:  # different drives on Windows
        return None
    rel = rel.replace(os.sep, "/")
    return None if rel == ".." or rel.startswith("../") else rel


def decision(kind: str, reason: str) -> dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": kind,
            "permissionDecisionReason": reason,
        }
    }


INTERPRETERS = {
    "python",
    "python3",
    "py",
    "Rscript",
    "R",
    "julia",
    "node",
    "ruby",
    "perl",
    "bash",
    "sh",
    "zsh",
    "uv",
    "uvx",
    "poetry",
    "pixi",
    "conda",
    "make",
    "pytest",
    "npm",
    "npx",
    "cargo",
}
SCRIPT_SUFFIXES = (".py", ".r", ".R", ".jl", ".js", ".mjs", ".ts", ".rb", ".pl", ".sh")
VALUE_FLAGS = {
    "--exclude-dir", "--exclude", "--include", "-g", "--glob", "--iglob", "--ignore-dir",
    "--ignore", "-e", "--regexp", "-f", "--file",
}  # fmt: skip


def split_segments(command: str) -> list[list[str]]:
    """Split a shell command into simple commands (on pipes and command separators)."""
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|")
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        tokens = command.split()
    segments: list[list[str]] = [[]]
    for token in tokens:
        if token and set(token) <= set(";&|"):
            segments.append([])
        else:
            segments[-1].append(token)
    return [seg for seg in segments if seg]


def runs_script(seg: list[str]) -> bool:
    """True for ``python script.py ...`` and similar: scripts may load off-desk data."""
    if os.path.basename(seg[0]) not in INTERPRETERS:
        return False
    if any(t in ("-c", "-e", "--eval", "-p") for t in seg[1:]):
        return False
    return any(t.endswith(SCRIPT_SUFFIXES) for t in seg[1:]) or seg[0] in ("make", "pytest")


def check_bash(
    command: str,
    root: Path,
    cwd: Path,
    patterns: list[tuple[re.Pattern[str], bool, bool]],
    dirs: list[str],
) -> tuple[str, str] | None:
    segments = split_segments(command)
    for seg in segments:
        if runs_script(seg):
            continue
        skip_next = False
        for token in seg:
            if skip_next:
                skip_next = False
                continue
            if token in VALUE_FLAGS:
                skip_next = True
                continue
            if token.startswith("-"):
                continue
            if "://" in token or token.startswith((":!", ":^", ":(exclude)", "!")):
                continue  # URLs and exclusion pathspecs or globs
            for piece in re.findall(r"[\w.~/\\-]+", token):
                if piece.startswith("-"):
                    continue
                rel = relative(root, cwd, piece)
                if rel is None or rel == ".":
                    continue
                if is_offdesk(patterns, rel, (root / rel).is_dir()):
                    return "ask", f"'{piece}' is off-desk (listed in {AGENTIGNORE})"
    if dirs and any(_unexcluded_recursive_search(seg, dirs, root, cwd) for seg in segments):
        names = ", ".join(dirs)
        grep_hint = " ".join(f"--exclude-dir={d}" for d in dirs)
        pathspec = " ".join(f"':!{d}'" for d in dirs)
        return (
            "deny",
            f"this recursive search would include off-desk paths ({names}). Exclude them, for "
            f"example grep -r {grep_hint} ..., rg --glob '!{dirs[0]}' ..., or "
            f"git grep ... -- {pathspec}",
        )
    return None


def _unexcluded_recursive_search(seg: list[str], dirs: list[str], root: Path, cwd: Path) -> bool:
    name = os.path.basename(seg[0])
    if name not in SEARCH_COMMANDS:
        return False
    joined = " ".join(seg)
    if any(d in joined for d in dirs) and ("exclude" in joined or "!" in joined):
        return False
    if name == "git":
        if len(seg) < 2 or seg[1] != "grep":
            return False
        if "--" in seg:
            specs = seg[seg.index("--") + 1 :]
            return any(_contains_offdesk(root, cwd, p, dirs) for p in specs)
        return _contains_offdesk(root, cwd, ".", dirs)
    if name in ("grep", "egrep", "fgrep"):
        recursive = any(
            t in ("-r", "-R", "--recursive", "--dereference-recursive")
            or (t.startswith("-") and not t.startswith("--") and ("r" in t or "R" in t))
            for t in seg[1:]
        )
        if not recursive:
            return False
    operands: list[str] = []
    skip_next = False
    for token in seg[1:]:
        if skip_next:
            skip_next = False
            continue
        if token in VALUE_FLAGS:
            skip_next = True
            continue
        if not token.startswith("-"):
            operands.append(token)
    explicit_pattern = any(t in ("-e", "--regexp", "-f", "--file") for t in seg[1:])
    paths = operands if explicit_pattern else operands[1:]
    if not paths:
        paths = ["."]
    return any(_contains_offdesk(root, cwd, p, dirs) for p in paths)


def _contains_offdesk(root: Path, cwd: Path, value: str, dirs: list[str]) -> bool:
    """True if searching ``value`` recursively would descend into an off-desk directory."""
    rel = relative(root, cwd, value)
    if rel is None:
        return False
    base = root if rel == "." else root / rel
    return base.is_dir() and any((base / d).is_dir() for d in dirs)


def check_grep(
    tool_input: dict[str, Any], root: Path, cwd: Path, dirs: list[str]
) -> tuple[str, str] | None:
    """A content search over a folder that holds off-desk directories, without excluding them."""
    if not dirs:
        return None
    path = tool_input.get("path")
    value = path if isinstance(path, str) and path else "."
    glob = tool_input.get("glob")
    if isinstance(glob, str) and glob.startswith("!") and any(d in glob for d in dirs):
        return None
    if not _contains_offdesk(root, cwd, value, dirs):
        return None
    names = ", ".join(dirs)
    return (
        "deny",
        f"this search would include off-desk paths ({names}). Search a narrower path, or pass "
        f"glob '!{dirs[0]}/**' to exclude them",
    )


def evaluate(payload: dict[str, Any], env: dict[str, str]) -> dict[str, Any] | None:
    mode = env.get("CLEANDESK_GUARD", "ask").strip().lower()
    if mode == "off":
        return None
    root = Path(env.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd())
    cwd = Path(payload.get("cwd") or root)
    lines = load_patterns(root)
    patterns = compile_patterns(lines)
    if not patterns:
        return None
    tool = str(payload.get("tool_name", ""))
    tool_input = payload.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return None
    found: tuple[str, str] | None = None
    if tool in FILE_TOOLS:
        for key in FILE_TOOLS[tool]:
            value = tool_input.get(key)
            if not isinstance(value, str) or not value:
                continue
            rel = relative(root, cwd, value)
            if rel is None or rel == ".":
                continue
            if is_offdesk(patterns, rel, (root / rel).is_dir()):
                found = ("ask", f"{rel} is off-desk (listed in {AGENTIGNORE})")
                break
        if found is None and tool == "Grep":
            found = check_grep(tool_input, root, cwd, offdesk_dirs(lines))
    elif tool == "Bash":
        command = tool_input.get("command")
        if isinstance(command, str):
            found = check_bash(command, root, cwd, patterns, offdesk_dirs(lines))
    if found is None:
        return None
    kind, reason = found
    if kind == "ask" and mode == "deny":
        kind = "deny"
    suffix = (
        " Ask the user for permission in this session first."
        if kind == "deny" and "is off-desk" in reason
        else ""
    )
    return decision(kind, f"cleandesk: {reason}.{suffix}")


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    if not isinstance(payload, dict):
        return 0
    try:
        result = evaluate(payload, dict(os.environ))
    except Exception as exc:  # a broken guard must never block the session
        print(f"cleandesk guard: {exc}", file=sys.stderr)
        return 0
    if result is not None:
        json.dump(result, sys.stdout)
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
