"""`cleandesk init`: set up a restricted area, .agentignore and access rules."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

from cleandesk.audit import find_imports
from cleandesk.project import AGENTIGNORE, Project, refuse_home
from cleandesk.sync import Change

RULES_HEADING = "## Restricted material"
GITIGNORE_MARK = "# cleandesk: restricted material that stays out of Git"
_DIR_RE = re.compile(r"^[A-Za-z0-9._\-]+$")


class ScaffoldError(ValueError):
    """Raised for invalid init options."""


def template(name: str, directory: str) -> str:
    text = resources.files("cleandesk").joinpath("templates", name).read_text(encoding="utf-8")
    return text.replace("{dir}", directory)


@dataclass
class InitPlan:
    changes: list[Change] = field(default_factory=list)
    directories: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def _create(plan: InitPlan, project: Project, rel: str, content: str) -> None:
    path = project.root / rel
    if path.exists():
        plan.notes.append(f"kept existing {rel}")
        return
    plan.changes.append(Change(rel, "init", None, content))


def _append_section(existing: str | None, section: str) -> str:
    if not existing or not existing.strip():
        return section
    sep = "" if existing.endswith("\n") else "\n"
    return existing + sep + "\n" + section


def instruction_targets(project: Project, explicit: list[str]) -> list[str]:
    """CLAUDE.md and/or AGENTS.md; only AGENTS.md when CLAUDE.md already imports it."""
    if explicit:
        return explicit
    found = [n for n in ("CLAUDE.md", "AGENTS.md") if (project.root / n).is_file()]
    if "CLAUDE.md" in found and "AGENTS.md" in found:
        claude = (project.root / "CLAUDE.md").read_text(encoding="utf-8-sig", errors="replace")
        if any(imp.lstrip("./") == "AGENTS.md" for _, imp in find_imports(claude)):
            found.remove("CLAUDE.md")
    return found or ["AGENTS.md"]


def plan_init(
    project: Project, *, directory: str = "restricted", instructions: list[str] | None = None
) -> InitPlan:
    if not _DIR_RE.match(directory) or directory in (".", ".."):
        raise ScaffoldError("the restricted directory must be a plain directory name")
    refuse_home(project.root)
    plan = InitPlan()
    root = project.root

    agentignore = root / AGENTIGNORE
    if agentignore.exists():
        text = agentignore.read_text(encoding="utf-8-sig", errors="replace")
        if not any(line.strip().strip("/") == directory for line in text.splitlines()):
            plan.changes.append(
                Change(AGENTIGNORE, "init", text, _append_section(text, f"/{directory}/\n"))
            )
        else:
            plan.notes.append(f"kept existing {AGENTIGNORE}")
    else:
        plan.changes.append(Change(AGENTIGNORE, "init", None, template("agentignore", directory)))

    _create(plan, project, f"{directory}/README.md", template("restricted-README.md", directory))
    _create(plan, project, f"{directory}/sources.md", template("sources.md", directory))
    _create(plan, project, f"{directory}/terms.txt", template("terms.txt", directory))
    for sub in ("docs", "data"):
        if not (root / directory / sub).is_dir():
            plan.directories.append(f"{directory}/{sub}")

    gitignore = _read(root / ".gitignore")
    if gitignore is None or GITIGNORE_MARK not in gitignore:
        block = "\n".join(
            [GITIGNORE_MARK, f"{directory}/docs/", f"{directory}/data/", f"{directory}/terms.txt"]
        )
        plan.changes.append(
            Change(".gitignore", "init", gitignore, _append_section(gitignore, block + "\n"))
        )

    section = template("access-rules.md", directory)
    for rel in instruction_targets(project, instructions or []):
        existing = _read(root / rel)
        if existing is not None and RULES_HEADING in existing:
            plan.notes.append(f"{rel} already has a '{RULES_HEADING}' section")
            continue
        plan.changes.append(Change(rel, "init", existing, _append_section(existing, section)))
    return plan


def apply_init(project: Project, plan: InitPlan) -> list[str]:
    written: list[str] = []
    for rel in plan.directories:
        (project.root / rel).mkdir(parents=True, exist_ok=True)
    for change in plan.changes:
        path = project.root / change.path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(change.new, encoding="utf-8", newline="\n")
        written.append(change.path)
    return written
