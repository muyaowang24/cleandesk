from __future__ import annotations

import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from cleandesk.project import Project

MakeTree = Callable[..., Path]


def write_tree(root: Path, files: dict[str, str | bytes]) -> None:
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:  # exact bytes on every platform: no newline translation on Windows
            path.write_text(content, encoding="utf-8", newline="")


@pytest.fixture
def make_tree(tmp_path: Path) -> MakeTree:
    """Create files under a fresh project directory; optionally make it a Git repository."""

    def make(files: dict[str, str | bytes], *, git: bool = False, name: str = "proj") -> Path:
        root = tmp_path / name
        root.mkdir(parents=True, exist_ok=True)
        write_tree(root, files)
        if git:
            run_git(root, "init", "-q")
            run_git(root, "add", "-A")
        return root

    return make


@pytest.fixture
def home(tmp_path: Path) -> Path:
    path = tmp_path / "home"
    path.mkdir()
    return path


def run_git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), "-c", "user.email=t@example.com", "-c", "user.name=t", *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout


def load(root: Path) -> Project:
    return Project.load(root)


# Strings that look like credentials are assembled at run time so that the repository itself
# never contains one (and secret scanners stay quiet).
def fake_github_token() -> str:
    return "gh" + "p_" + "A1b2C3d4" * 5


def fake_aws_key() -> str:
    return "AK" + "IA" + "ABCDEFGHIJKLMNOP"


def fake_private_key_header() -> str:
    return "-----BEGIN " + "RSA PRIVATE KEY-----"


def personal_path() -> str:
    return "/Us" + "ers/jsmith/projects/x"
