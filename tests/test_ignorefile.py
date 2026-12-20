from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from cleandesk.ignorefile import IgnoreSpec, normalize, parse_line


def spec(*lines: str) -> IgnoreSpec:
    return IgnoreSpec.from_lines(lines)


@pytest.mark.parametrize(
    ("pattern", "path", "is_dir", "expected"),
    [
        ("restricted/", "restricted", True, True),
        ("restricted/", "restricted/a.pdf", False, True),
        ("restricted/", "sub/restricted/a.pdf", False, True),
        ("restricted/", "restricted", False, False),
        ("/restricted/", "sub/restricted/a.pdf", False, False),
        ("/restricted/", "restricted/x/y.txt", False, True),
        ("*.pem", "a/b/key.pem", False, True),
        ("*.pem", "key.pem.txt", False, False),
        ("data/raw/*.csv", "data/raw/x.csv", False, True),
        ("data/raw/*.csv", "x/data/raw/x.csv", False, False),
        ("data/raw/*.csv", "data/raw/sub/x.csv", False, False),
        ("**/secrets", "a/b/secrets", True, True),
        ("**/secrets", "a/b/secrets/k.txt", False, True),
        ("a/**/b", "a/b", False, True),
        ("a/**/b", "a/x/y/b", False, True),
        ("a/**", "a/x/y", False, True),
        ("a/**", "a", True, False),
        ("doc?.md", "doc1.md", False, True),
        ("doc?.md", "doc/.md", False, False),
        ("[abc].txt", "b.txt", False, True),
        ("[!abc].txt", "d.txt", False, True),
        ("[!abc].txt", "a.txt", False, False),
        ("\\#notes", "#notes", False, True),
        ("\\!bang", "!bang", False, True),
        ("name\\ ", "name ", False, True),
        (".env", "config/.env", False, True),
    ],
)
def test_match(pattern: str, path: str, is_dir: bool, expected: bool) -> None:
    assert spec(pattern).match(path, is_dir) is expected


def test_comments_and_blank_lines_are_ignored() -> None:
    assert parse_line("# comment") is None
    assert parse_line("") is None
    assert parse_line("   ") is None
    assert not spec("# restricted/").match("restricted/a")


def test_negation_reincludes_a_file() -> None:
    s = spec("*.log", "!keep.log")
    assert s.match("x.log")
    assert not s.match("keep.log")


def test_negation_cannot_reinclude_below_an_ignored_directory() -> None:
    s = spec("restricted/", "!restricted/README.md")
    assert s.match("restricted/README.md")


def test_negation_of_directory_contents() -> None:
    s = spec("restricted/*", "!restricted/keep/")
    assert s.match("restricted/a.txt")
    assert not s.match("restricted/keep/b.txt")


def test_normalize() -> None:
    assert normalize("./a//b/") == "a/b"
    assert normalize("a\\b\\c") == "a/b/c"


def test_spec_addition_and_bool() -> None:
    assert not IgnoreSpec()
    combined = spec("a/") + spec("b/")
    assert combined.match("a/x") and combined.match("b/x")


def test_from_missing_file(tmp_path: Path) -> None:
    assert not IgnoreSpec.from_file(tmp_path / "nope")


DIFFERENTIAL_PATTERNS = [
    "restricted/",
    "/build",
    "*.pem",
    "docs/**/draft*.md",
    "!docs/keep/draft-ok.md",
    "data/raw/",
    "**/secret",
    "a?c.txt",
    "[xy]z.txt",
    "logs/*",
    "!logs/keep/",
]
DIFFERENTIAL_FILES = [
    "restricted/paper.pdf",
    "sub/restricted/x.txt",
    "build/out.o",
    "sub/build/out.o",
    "keys/server.pem",
    "docs/a/b/draft1.md",
    "docs/keep/draft-ok.md",
    "docs/final.md",
    "data/raw/x.csv",
    "data/clean/x.csv",
    "deep/secret/k.txt",
    "abc.txt",
    "a/c.txt",
    "xz.txt",
    "logs/today.log",
    "logs/keep/old.log",
    "src/main.py",
]


@pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")
def test_agrees_with_git_check_ignore(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / ".gitignore").write_text("\n".join(DIFFERENTIAL_PATTERNS) + "\n", encoding="utf-8")
    for rel in DIFFERENTIAL_FILES:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x", encoding="utf-8")
    # NUL-separated input and output, so that no newline translation happens (Windows).
    proc = subprocess.run(
        ["git", "-C", str(root), "check-ignore", "--no-index", "--stdin", "-z"],
        input="\0".join(DIFFERENTIAL_FILES).encode() + b"\0",
        capture_output=True,
        check=False,
    )
    ignored_by_git = {p for p in proc.stdout.decode().split("\0") if p}
    ours = spec(*DIFFERENTIAL_PATTERNS)
    for rel in DIFFERENTIAL_FILES:
        assert ours.match(rel) == (rel in ignored_by_git), rel


def test_byte_order_mark_and_invalid_ranges(tmp_path: Path) -> None:
    path = tmp_path / ".agentignore"
    path.write_bytes(b"\xef\xbb\xbfrestricted/\nlog[z-a].txt\ncaf\xe9/\n")
    spec = IgnoreSpec.from_file(path)
    assert spec.match("restricted/a.md")
    assert spec.match("log[z-a].txt") and not spec.match("logb.txt")
