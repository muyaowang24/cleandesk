from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import pytest

from cleandesk import guard
from conftest import MakeTree

PLUGIN_COPY = (
    Path(__file__).resolve().parents[1] / "plugins" / "cleandesk-guard" / "hooks" / "guard.py"
)


@pytest.fixture
def project(make_tree: MakeTree) -> Path:
    return make_tree(
        {
            ".agentignore": "restricted/\n*.pem\n",
            "restricted/sources.md": "x",
            "src/app.py": "x",
            "keys/server.pem": "x",
        }
    )


def run(root: Path, tool: str, tool_input: dict[str, Any], **env: str) -> dict[str, Any] | None:
    payload = {"tool_name": tool, "tool_input": tool_input, "cwd": str(root)}
    return guard.evaluate(payload, {"CLAUDE_PROJECT_DIR": str(root), **env})


def kind(result: dict[str, Any] | None) -> str | None:
    return None if result is None else result["hookSpecificOutput"]["permissionDecision"]


def test_file_tools(project: Path) -> None:
    assert (
        kind(run(project, "Read", {"file_path": str(project / "restricted/sources.md")})) == "ask"
    )
    assert kind(run(project, "Read", {"file_path": "restricted/sources.md"})) == "ask"
    assert kind(run(project, "Edit", {"file_path": str(project / "keys/server.pem")})) == "ask"
    assert (
        kind(run(project, "Grep", {"pattern": "x", "path": str(project / "restricted")})) == "ask"
    )
    assert kind(run(project, "Read", {"file_path": str(project / "src/app.py")})) is None
    assert kind(run(project, "Read", {"file_path": "/etc/hosts"})) is None


def test_broad_content_searches_must_exclude_offdesk_dirs(project: Path) -> None:
    assert kind(run(project, "Grep", {"pattern": "x"})) == "deny"
    assert kind(run(project, "Grep", {"pattern": "x", "path": str(project)})) == "deny"
    excluded = {"pattern": "x", "path": str(project), "glob": "!restricted/**"}
    assert kind(run(project, "Grep", excluded)) is None
    assert kind(run(project, "Grep", {"pattern": "x", "path": str(project / "src")})) is None
    assert kind(run(project, "Glob", {"pattern": "**/*.md"})) is None  # names only
    reason = run(project, "Grep", {"pattern": "x"})
    assert reason is not None
    text = reason["hookSpecificOutput"]["permissionDecisionReason"]
    assert "!restricted/**" in text and "permission" not in text


def test_modes(project: Path) -> None:
    args = ("Read", {"file_path": "restricted/sources.md"})
    assert kind(run(project, *args, CLEANDESK_GUARD="deny")) == "deny"
    assert run(project, *args, CLEANDESK_GUARD="off") is None
    reason = run(project, *args, CLEANDESK_GUARD="deny")
    assert reason is not None
    assert "permission" in reason["hookSpecificOutput"]["permissionDecisionReason"]


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("cat restricted/sources.md", "ask"),
        ("head -n 5 keys/server.pem", "ask"),
        ("cd restricted && ls", "ask"),
        ("wc -l < restricted/sources.md", "ask"),
        ("grep -rn foo .", "deny"),
        ("grep -r foo", "deny"),
        ("rg foo", "deny"),
        ("git grep foo", "deny"),
        ("grep -rn --exclude-dir=restricted foo .", None),
        ("rg --glob '!restricted' foo", None),
        ("git grep foo -- ':!restricted'", None),
        ("grep -rn foo src/", None),
        ("grep foo src/app.py", None),
        ("python scripts/load.py --data restricted/data/x.csv", None),
        ("python -c \"open('restricted/sources.md').read()\"", "ask"),
        ("ls -la", None),
        ("echo done", None),
    ],
)
def test_bash(project: Path, command: str, expected: str | None) -> None:
    assert kind(run(project, "Bash", {"command": command})) == expected


def test_no_agentignore_defaults_to_restricted(make_tree: MakeTree) -> None:
    root = make_tree({"restricted/a.txt": "x"}, name="noignore")
    assert kind(run(root, "Read", {"file_path": "restricted/a.txt"})) == "ask"


def test_main_reads_stdin(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {"tool_name": "Read", "tool_input": {"file_path": "restricted/sources.md"}}
    payload["cwd"] = str(project)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(project))
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(payload)))
    out = io.StringIO()
    monkeypatch.setattr("sys.stdout", out)
    assert guard.main() == 0
    assert json.loads(out.getvalue())["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_main_ignores_bad_input(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("not json"))
    assert guard.main() == 0


def test_matcher_agrees_with_ignorefile() -> None:
    from cleandesk.ignorefile import IgnoreSpec

    lines = ["restricted/", "/build", "*.pem", "docs/**/draft*.md", "!docs/ok.md", "[ab]?.txt"]
    paths = ["restricted/x", "a/restricted/y", "build/o", "x/build/o", "k.pem", "docs/a/draft1.md",
             "docs/ok.md", "ax.txt", "cx.txt"]  # fmt: skip
    compiled = guard.compile_patterns(lines)
    spec = IgnoreSpec.from_lines(lines)
    for p in paths:
        assert guard.is_offdesk(compiled, p, False) == spec.match(p), p


@pytest.mark.skipif(not PLUGIN_COPY.exists(), reason="plugin copy not present")
def test_plugin_copy_is_identical() -> None:
    source = Path(guard.__file__).read_bytes()
    assert PLUGIN_COPY.read_bytes() == source


@pytest.mark.parametrize(
    "command",
    [
        "git log --oneline | rg fix",
        "ps aux | rg python",
        "git grep -n TODO src/",
        'git commit -m "Isolate restricted material"',
        'echo "restricted"',
        "echo restricted",
        "grep -n restricted README.md",
        "rg -n restricted src/",
        'gh pr create --title "Document the restricted area"',
        "ls -la src",
        "npm test",
        "git status",
    ],
)
def test_honest_commands_pass(project: Path, command: str) -> None:
    assert kind(run(project, "Bash", {"command": command})) is None


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("python3 build.py\ncat restricted/sources.md", "ask"),
        ("tail -f restricted/sources.md", "ask"),
        ("cat -e restricted/sources.md", "ask"),
        ("cd src && cat ../restricted/sources.md", "ask"),
        ("rg foo > out.txt", "deny"),
        ("rg foo 2>/dev/null", "deny"),
        ("less restricted/sources.md", "ask"),
        ("cat ./restricted/sources.md", "ask"),
    ],
)
def test_commands_that_reach_offdesk_paths(project: Path, command: str, expected: str) -> None:
    assert kind(run(project, "Bash", {"command": command})) == expected


def test_glob_pattern_into_offdesk_folder(project: Path) -> None:
    assert kind(run(project, "Glob", {"pattern": "restricted/**/*.md"})) == "ask"
    assert kind(run(project, "Glob", {"pattern": "src/**/*.py"})) is None


def test_paths_with_spaces_bom_and_bad_patterns(make_tree: MakeTree) -> None:
    root = make_tree(
        {
            ".agentignore": "\ufeffsecret notes/\nlog[z-a].txt\n",
            "secret notes/plan.md": "x",
        },
        name="odd",
    )
    assert kind(run(root, "Bash", {"command": 'cat "secret notes/plan.md"'})) == "ask"
    assert kind(run(root, "Read", {"file_path": "secret notes/plan.md"})) == "ask"


@pytest.mark.skipif(not guard.CASE_INSENSITIVE, reason="case-sensitive file system")
def test_case_insensitive_file_systems(project: Path) -> None:
    assert kind(run(project, "Bash", {"command": "cat Restricted/sources.md"})) == "ask"
