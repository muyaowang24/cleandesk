#!/usr/bin/env python3
"""Claude Code PreToolUse hook: keep the agent away from off-desk paths.

Reads the hook input (JSON) on stdin and prints a permission decision:

* a file tool (Read, Edit, Write, NotebookEdit, Grep, Glob) or a shell command that names a
  path listed in ``.agentignore`` -> "ask", so the user decides in this session;
* a content search over a folder that holds an off-desk directory, without excluding it
  (Claude Code's Grep, ``grep -r``, ``rg``, ``ag``, ``ack``, ``git grep``) -> "deny", with a
  reason that tells the agent how to exclude it.

This is a guard rail for an honest agent, not a security boundary. Settings:
``CLEANDESK_GUARD=ask`` (default), ``deny`` (block instead of asking) or ``off``.

This file must stay self-contained (standard library only): the Claude Code plugin ships a copy
at plugins/cleandesk-guard/hooks/guard.py, and a test checks that both copies are identical.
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
DEFAULT_PATTERNS = ["/restricted/"]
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
SEARCH_COMMANDS = {"grep", "egrep", "fgrep", "rg", "ag", "ack"}
# Flags of search commands that take a value (the next word is not a path).
SEARCH_VALUE_FLAGS = {
    "-e", "--regexp", "-f", "--file", "--exclude-dir", "--exclude", "--include", "-g", "--glob",
    "--iglob", "--ignore-dir", "--ignore", "-A", "-B", "-C", "-m", "--max-count", "-t", "--type",
    "-T", "--type-not", "--after-context", "--before-context", "--context",
}  # fmt: skip
# Commands whose bare words (without a "/") are file or folder names.
FILE_COMMANDS = {
    "cat", "less", "more", "head", "tail", "ls", "cd", "pushd", "cp", "mv", "rm", "du", "tree",
    "find", "tar", "zip", "unzip", "open", "xdg-open", "code", "vim", "vi", "nvim", "nano",
    "emacs", "wc", "sort", "uniq", "diff", "file", "stat", "bat", "nl", "od", "xxd", "hexdump",
    "strings", "sed", "awk", "jq", "yq", "cut", "paste", "tac", "column", "source", ".", "shasum",
    "md5sum", "sha256sum", "base64", "iconv", "pdftotext", "rsync", "scp", "touch", "ln",
}  # fmt: skip
INTERPRETERS = {
    "python", "python3", "py", "Rscript", "R", "julia", "node", "ruby", "perl", "bash", "sh",
    "zsh", "uv", "uvx", "poetry", "pixi", "conda", "make", "pytest", "npm", "npx", "cargo",
}  # fmt: skip
SCRIPT_SUFFIXES = (".py", ".r", ".R", ".jl", ".js", ".mjs", ".ts", ".rb", ".pl", ".sh")
REDIRECTS = {">", ">>", "<", "<<", "<<<", ">&", "&>", "&>>", "<>", ">|"}
CASE_INSENSITIVE = sys.platform in ("darwin", "win32")
_DRIVE_RE = re.compile(r"^[A-Za-z]:[\\/]")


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


Patterns = list[tuple["re.Pattern[str]", bool, bool]]


def compile_patterns(lines: list[str], ignore_case: bool = False) -> Patterns:
    """Return ``(regex, negated, dir_only)`` for each pattern line."""
    flags = re.DOTALL | (re.IGNORECASE if ignore_case else 0)
    compiled: Patterns = []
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
        prefix = "" if anchored else "(?:.*/)?"
        try:
            regex = re.compile(prefix + _translate(text), flags)
        except re.error:  # an invalid range such as [z-a]: match the text literally
            regex = re.compile(prefix + re.escape(text), flags)
        compiled.append((regex, negated, dir_only))
    return compiled


def is_offdesk(patterns: Patterns, rel: str, is_dir: bool) -> bool:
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
    try:
        text = (root / AGENTIGNORE).read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return list(DEFAULT_PATTERNS)
    return text.splitlines()


def offdesk_dirs(lines: list[str]) -> list[str]:
    """Plain directory names from the patterns (``/restricted/`` -> ``restricted``)."""
    names = []
    for line in lines:
        text = line.strip()
        if not text or text.startswith(("#", "!")) or any(c in text for c in "*?["):
            continue
        name = text.strip("/")
        if name and "/" not in name and text.endswith("/") and name not in names:
            names.append(name)
    return names


def relative(root: Path, cwd: Path, value: str) -> str | None:
    """Path relative to the project root, or None if it lies outside."""
    try:
        raw = os.path.expanduser(value)
    except (RuntimeError, KeyError):
        raw = value
    path = Path(raw) if _DRIVE_RE.match(raw) or os.path.isabs(raw) else cwd / raw
    try:
        rel = os.path.relpath(os.path.normpath(path), root)
    except ValueError:  # different drives on Windows
        return None
    rel = rel.replace(os.sep, "/").replace("\\", "/")
    return None if rel == ".." or rel.startswith("../") else rel


def decision(kind: str, reason: str) -> dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": kind,
            "permissionDecisionReason": reason,
        }
    }


def split_segments(command: str) -> list[tuple[list[str], bool]]:
    """Split a shell command into simple commands; flag those that read from a pipe."""
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|<>\n")
        lexer.whitespace = " \t\r"
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        tokens = command.split()
    segments: list[tuple[list[str], bool]] = [([], False)]
    for token in tokens:
        if token and set(token) <= set(";&|\n"):
            segments.append(([], token in ("|", "|&")))
        else:
            segments[-1][0].append(token)
    return [(seg, piped) for seg, piped in segments if seg]


def strip_redirects(seg: list[str]) -> tuple[list[str], list[str]]:
    """Remove redirections (``> out``, ``< in``, ``2>/dev/null``); return words and targets."""
    words: list[str] = []
    targets: list[str] = []
    i = 0
    while i < len(seg):
        token = seg[i]
        if token in REDIRECTS:
            if words and words[-1].isdigit():
                words.pop()  # the file descriptor of 2> and similar
            if i + 1 < len(seg) and not seg[i + 1].startswith("&"):
                targets.append(seg[i + 1])
            i += 2
            continue
        words.append(token)
        i += 1
    return words, [t for t in targets if t not in ("/dev/null", "-")]


def search_operands(words: list[str]) -> list[str]:
    """Path operands of a search command (after the pattern); [] if none were given."""
    start = 2 if os.path.basename(words[0]) == "git" else 1
    rest = words[start:]
    if "--" in rest:
        return [w for w in rest[rest.index("--") + 1 :] if w]
    operands: list[str] = []
    skip_value = False
    explicit_pattern = False
    for word in rest:
        if skip_value:
            skip_value = False
            continue
        if word in SEARCH_VALUE_FLAGS:
            skip_value = True
            explicit_pattern |= word in ("-e", "--regexp", "-f", "--file")
            continue
        if word.startswith("-"):
            continue
        operands.append(word)
    return operands if explicit_pattern else operands[1:]


def candidate_paths(word: str) -> list[str]:
    """Path-like pieces of a word (inline code, VAR=value; quoted paths with spaces stay whole)."""
    if any(ch.isspace() for ch in word) or _DRIVE_RE.match(word):
        return [word]
    return re.findall(r"[\w.~/\\-]+", word)


def runs_script(words: list[str]) -> bool:
    """True for ``python script.py ...`` and similar: scripts may load off-desk data."""
    if os.path.basename(words[0]) not in INTERPRETERS:
        return False
    if any(t in ("-c", "-e", "--eval", "-p") for t in words[1:]):
        return False
    return any(t.endswith(SCRIPT_SUFFIXES) for t in words[1:]) or words[0] in ("make", "pytest")


class Guard:
    """Decisions for one hook call."""

    def __init__(self, root: Path, cwd: Path, lines: list[str]) -> None:
        self.root = root
        self.cwd = cwd
        self.patterns = compile_patterns(lines, ignore_case=CASE_INSENSITIVE)
        self.dirs = offdesk_dirs(lines)

    def offdesk(self, value: str, cwd: Path) -> str | None:
        """The relative path if ``value`` names an off-desk path, else None."""
        rel = relative(self.root, cwd, value)
        if rel is None or rel in ("", "."):
            return None
        return rel if is_offdesk(self.patterns, rel, (self.root / rel).is_dir()) else None

    def contains_offdesk(self, value: str, cwd: Path) -> bool:
        """True if searching ``value`` recursively would descend into an off-desk directory."""
        rel = relative(self.root, cwd, value)
        if rel is None:
            return False
        base = self.root if rel in ("", ".") else self.root / rel
        return base.is_dir() and any((base / d).is_dir() for d in self.dirs)

    def search_reason(self) -> str:
        names = ", ".join(self.dirs)
        grep_hint = " ".join(f"--exclude-dir={d}" for d in self.dirs)
        pathspec = " ".join(f"':!{d}'" for d in self.dirs)
        return (
            f"this search would include off-desk paths ({names}). Exclude them, for example "
            f"grep -r {grep_hint} ..., rg --glob '!{self.dirs[0]}' ..., or "
            f"git grep ... -- {pathspec}"
        )

    def check_tool(self, tool: str, tool_input: dict[str, Any]) -> tuple[str, str] | None:
        for key in FILE_TOOLS[tool]:
            value = tool_input.get(key)
            if isinstance(value, str) and value:
                rel = self.offdesk(value, self.cwd)
                if rel:
                    return "ask", f"{rel} is off-desk (listed in {AGENTIGNORE})"
        if tool == "Glob":
            pattern = tool_input.get("pattern")
            base = tool_input.get("path")
            if isinstance(pattern, str):
                fixed = re.split(r"[*?\[{]", pattern, maxsplit=1)[0].rstrip("/")
                start = Path(base) if isinstance(base, str) and base else Path(".")
                rel = self.offdesk(str(start / fixed), self.cwd) if fixed else None
                if rel:
                    return "ask", f"{rel} is off-desk (listed in {AGENTIGNORE})"
        if tool == "Grep" and self.dirs:
            path = tool_input.get("path")
            value = path if isinstance(path, str) and path else "."
            glob = tool_input.get("glob")
            excluded = isinstance(glob, str) and glob.startswith("!")
            excluded = excluded and any(d in str(glob) for d in self.dirs)
            if not excluded and self.contains_offdesk(value, self.cwd):
                names = ", ".join(self.dirs)
                return (
                    "deny",
                    f"this search would include off-desk paths ({names}). Search a narrower "
                    f"path, or pass glob '!{self.dirs[0]}/**' to exclude them",
                )
        return None

    def check_bash(self, command: str) -> tuple[str, str] | None:
        cwd = self.cwd
        for seg, piped in split_segments(command):
            words, targets = strip_redirects(seg)
            for target in targets:  # redirection targets are always paths
                rel = self.offdesk(target, cwd)
                if rel:
                    return "ask", f"'{target}' is off-desk (listed in {AGENTIGNORE})"
            if not words:
                continue
            name = os.path.basename(words[0])
            if name == "cd" and len(words) > 1 and not words[1].startswith("-"):
                rel = self.offdesk(words[1], cwd)
                if rel:
                    return "ask", f"'{words[1]}' is off-desk (listed in {AGENTIGNORE})"
                cwd = Path(os.path.normpath(cwd / os.path.expanduser(words[1])))
                continue
            if runs_script(words):
                continue
            found = self._check_words(name, words, cwd)
            if found:
                return found
            if self.dirs and not piped and self._unexcluded_search(name, words, cwd):
                return "deny", self.search_reason()
        return None

    def _check_words(self, name: str, words: list[str], cwd: Path) -> tuple[str, str] | None:
        is_search = name in SEARCH_COMMANDS or (name == "git" and words[1:2] == ["grep"])
        operands = set(search_operands(words)) if is_search else set()
        skip_value = False
        for word in words[1:]:
            if skip_value:
                skip_value = False
                continue
            if is_search and word in SEARCH_VALUE_FLAGS:
                skip_value = True
                continue
            if word.startswith("-") or "://" in word:
                continue
            if word.startswith((":!", ":^", ":(exclude)", "!")):
                continue  # exclusion pathspecs and globs
            if is_search and word not in operands:
                continue  # the search pattern, or git's subcommand
            for piece in candidate_paths(word):
                if "/" not in piece and "\\" not in piece and name not in FILE_COMMANDS:
                    continue  # a bare word (a message, a pattern), not a path
                rel = self.offdesk(piece, cwd)
                if rel:
                    return "ask", f"'{piece}' is off-desk (listed in {AGENTIGNORE})"
        return None

    def _unexcluded_search(self, name: str, words: list[str], cwd: Path) -> bool:
        joined = " ".join(words)
        if any(d in joined for d in self.dirs) and ("exclude" in joined or "!" in joined):
            return False
        if name == "git":
            if words[1:2] != ["grep"]:
                return False
        elif name in ("grep", "egrep", "fgrep"):
            recursive = any(
                t in ("-r", "-R", "--recursive", "--dereference-recursive")
                or (t.startswith("-") and not t.startswith("--") and ("r" in t or "R" in t))
                for t in words[1:]
            )
            if not recursive:
                return False
        elif name not in SEARCH_COMMANDS:
            return False
        paths = search_operands(words) or ["."]
        return any(self.contains_offdesk(p, cwd) for p in paths)


def evaluate(payload: dict[str, Any], env: dict[str, str]) -> dict[str, Any] | None:
    mode = env.get("CLEANDESK_GUARD", "ask").strip().lower()
    if mode == "off":
        return None
    root = Path(env.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd())
    cwd = Path(payload.get("cwd") or root)
    guard = Guard(root, cwd, load_patterns(root))
    if not guard.patterns:
        return None
    tool = str(payload.get("tool_name", ""))
    tool_input = payload.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return None
    found: tuple[str, str] | None = None
    if tool in FILE_TOOLS:
        found = guard.check_tool(tool, tool_input)
    elif tool == "Bash":
        command = tool_input.get("command")
        if isinstance(command, str):
            found = guard.check_bash(command)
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
