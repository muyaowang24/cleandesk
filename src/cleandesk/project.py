"""Project discovery: root directory, configuration, off-desk paths and file listing."""

from __future__ import annotations

import os
import subprocess
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cleandesk.ignorefile import IgnoreSpec, normalize

AGENTIGNORE = ".agentignore"
DEFAULT_RESTRICTED = "/restricted/"
CONFIG_FILES = ("cleandesk.toml", ".cleandesk.toml")

# Directories that are never worth walking when the project is not a Git repository.
SKIP_DIRS = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".tox",
        ".nox",
        ".gradle",
        ".next",
        ".cache",
    }
)

# Extensions whose content is not plain text. Their file names are still scanned.
BINARY_EXTENSIONS = frozenset(
    {
        ".7z", ".a", ".bin", ".bmp", ".bz2", ".class", ".db", ".dll", ".doc", ".docx", ".dylib",
        ".eot", ".exe", ".feather", ".gif", ".gz", ".h5", ".hdf5", ".ico", ".jar", ".jpeg",
        ".jpg", ".mov", ".mp3", ".mp4", ".npy", ".npz", ".numbers", ".o", ".otf",
        ".pages", ".parquet", ".pdf", ".pickle", ".pkl", ".png", ".ppt", ".pptx", ".psd",
        ".pyc", ".rar", ".rdata", ".rds", ".so", ".sqlite", ".tar", ".tgz", ".tif", ".tiff",
        ".ttf", ".wav", ".webp", ".whl", ".woff", ".woff2", ".xls", ".xlsx", ".xz", ".zip",
    }
)  # fmt: skip

# Binary formats that agents can still open and read (Claude Code reads PDFs and images).
READABLE_DOCUMENTS = frozenset(
    {".pdf", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".docx", ".pptx", ".xlsx"}
)

DEFAULT_MAX_BYTES = 2_000_000


class ConfigError(ValueError):
    """Raised for an unreadable or invalid configuration."""


@dataclass
class Config:
    """Settings from cleandesk.toml, .cleandesk.toml or [tool.cleandesk] in pyproject.toml."""

    terms: str | None = None
    budget: int = 0
    max_bytes: int = DEFAULT_MAX_BYTES
    targets: list[str] = field(default_factory=list)
    claude_mode: str = "ask"
    source: str | None = None

    @classmethod
    def load(cls, root: Path) -> Config:
        data: dict[str, Any] | None = None
        source: str | None = None
        for name in CONFIG_FILES:
            path = root / name
            if path.is_file():
                data, source = _read_toml(path), name
                break
        if data is None:
            pyproject = root / "pyproject.toml"
            if pyproject.is_file():
                try:
                    tool = _read_toml(pyproject).get("tool", {})
                except ConfigError:
                    tool = {}  # a broken pyproject.toml is not ours to report
                if isinstance(tool, dict) and isinstance(tool.get("cleandesk"), dict):
                    data, source = tool["cleandesk"], "pyproject.toml [tool.cleandesk]"
        if data is None:
            return cls()
        return cls._from_dict(data, source)

    @classmethod
    def _from_dict(cls, data: dict[str, Any], source: str | None) -> Config:
        known = {"terms", "budget", "max_bytes", "targets", "claude_mode"}
        unknown = sorted(set(data) - known)
        if unknown:
            raise ConfigError(f"{source}: unknown setting(s): {', '.join(unknown)}")
        cfg = cls(source=source)
        if "terms" in data:
            cfg.terms = _expect(data, "terms", str, source)
        if "budget" in data:
            cfg.budget = _expect(data, "budget", int, source)
        if "max_bytes" in data:
            cfg.max_bytes = _expect(data, "max_bytes", int, source)
        if "targets" in data:
            cfg.targets = _expect_str_list(data, "targets", source)
        if "claude_mode" in data:
            mode = _expect(data, "claude_mode", str, source)
            if mode not in ("ask", "deny"):
                raise ConfigError(f"{source}: claude_mode must be 'ask' or 'deny'")
            cfg.claude_mode = mode
        return cfg


def _read_toml(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as fh:
            return tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"{path.name}: {exc}") from None


def _expect(data: dict[str, Any], key: str, kind: type, source: str | None) -> Any:
    value = data[key]
    if not isinstance(value, kind) or (kind is int and isinstance(value, bool)):
        raise ConfigError(f"{source}: '{key}' must be of type {kind.__name__}")
    return value


def _expect_str_list(data: dict[str, Any], key: str, source: str | None) -> list[str]:
    value = data[key]
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ConfigError(f"{source}: '{key}' must be a list of strings")
    return list(value)


def refuse_home(root: Path) -> None:
    """Never write project files into the home directory: its .claude/settings.json is global."""
    try:
        is_home = root.resolve() == Path.home().resolve()
    except (OSError, RuntimeError):
        is_home = False
    if is_home:
        raise ConfigError(
            f"{root} is your home directory; run cleandesk inside a project (or pass -C DIR)"
        )


def find_root(start: Path) -> Path:
    """Return the nearest ancestor of ``start`` that contains ``.git``, else ``start``."""
    start = start.resolve()
    for directory in (start, *start.parents):
        if (directory / ".git").exists():
            return directory
    return start


@dataclass
class Project:
    """A project directory as an agent sees it."""

    root: Path
    config: Config
    offdesk: IgnoreSpec
    offdesk_source: str | None
    is_git: bool

    @classmethod
    def load(cls, start: Path, extra_offdesk: Iterable[str] = ()) -> Project:
        root = find_root(start)
        config = Config.load(root)
        spec, source = load_offdesk(root, extra_offdesk)
        return cls(
            root=root,
            config=config,
            offdesk=spec,
            offdesk_source=source,
            is_git=(root / ".git").exists(),
        )

    def rel(self, path: Path) -> str:
        """Return ``path`` relative to the root with ``/`` separators ("" for the root)."""
        rel = normalize(os.path.relpath(path, self.root))
        return "" if rel == "." else rel

    def is_offdesk(self, rel: str, is_dir: bool = False) -> bool:
        return self.offdesk.match(rel, is_dir)

    def files(self, include_ignored: bool = False, include_offdesk: bool = False) -> list[str]:
        """Working files (relative paths): Git-visible files, or a walk of the tree.

        Off-desk paths (listed in .agentignore) are left out unless ``include_offdesk``.
        """
        names = None if include_ignored else git_files(self.root) if self.is_git else None
        if names is None:
            names = list(walk_files(self.root))
        return sorted(
            n for n in names if n != ".git" and (include_offdesk or not self.is_offdesk(n))
        )

    def offdesk_dirs(self) -> list[str]:
        """Plain directory names among the off-desk patterns (``restricted/`` -> ``restricted``)."""
        names: list[str] = []
        for pattern in self.offdesk.patterns:
            text = pattern.text.strip()
            if pattern.negated or not pattern.dir_only or any(c in text for c in "*?["):
                continue
            name = text.strip("/")
            if name and "/" not in name and name not in names:
                names.append(name)
        return names


def load_offdesk(root: Path, extra: Iterable[str] = ()) -> tuple[IgnoreSpec, str | None]:
    """Off-desk patterns: .agentignore if present, else ``restricted/``; plus ``extra``."""
    path = root / AGENTIGNORE
    extra_spec = IgnoreSpec.from_lines(extra)
    if path.is_file():
        return IgnoreSpec.from_file(path) + extra_spec, AGENTIGNORE
    return IgnoreSpec.from_lines([DEFAULT_RESTRICTED]) + extra_spec, None


def git_files(root: Path) -> list[str] | None:
    """Tracked plus untracked, not ignored files, or None if Git is unavailable."""
    try:
        proc = subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "ls-files",
                "-z",
                "--cached",
                "--others",
                "--exclude-standard",
            ],
            capture_output=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    names = proc.stdout.decode("utf-8", errors="surrogateescape").split("\0")
    return sorted({n for n in names if n and (root / n).is_file()})


def walk_files(root: Path) -> Iterable[str]:
    """Walk the tree, skipping version-control and dependency directories.

    Used when Git is not available. The root's .gitignore is honored, so that the result stays
    close to what Git would list.
    """
    ignored = IgnoreSpec.from_file(root / ".gitignore")
    for dirpath, dirnames, filenames in os.walk(root):
        base = Path(dirpath)
        rel_dir = normalize(os.path.relpath(base, root)) if base != root else ""
        prefix = f"{rel_dir}/" if rel_dir else ""
        dirnames[:] = sorted(
            d for d in dirnames if d not in SKIP_DIRS and not ignored.match(prefix + d, True)
        )
        for name in sorted(filenames):
            rel = prefix + name
            if not ignored.match(rel):
                yield rel


def read_text(path: Path, max_bytes: int = DEFAULT_MAX_BYTES) -> tuple[str | None, str | None]:
    """Read a text file; return ``(text, None)`` or ``(None, reason)`` when skipped."""
    if path.suffix.lower() in BINARY_EXTENSIONS:
        return None, "binary"
    try:
        if path.stat().st_size > max_bytes:
            return None, "too large"
        data = path.read_bytes()
    except OSError:
        return None, "unreadable"
    if b"\0" in data[:8192]:
        return None, "binary"
    return data.decode("utf-8", errors="replace"), None
