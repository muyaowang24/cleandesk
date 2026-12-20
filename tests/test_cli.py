from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from cleandesk import __version__
from cleandesk.cli import main
from conftest import MakeTree, fake_github_token


def cli(*args: str) -> tuple[int, str]:
    out = io.StringIO()
    code = main([*args], out=out)
    return code, out.getvalue()


@pytest.fixture(autouse=True)
def isolated(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "fakehome"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "fakehome"))
    monkeypatch.delenv("CLEANDESK_TERMS", raising=False)
    monkeypatch.delenv("CLEANDESK_TERMS_FILE", raising=False)


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main(["--version"])
    assert __version__ in capsys.readouterr().out


def test_help_without_command() -> None:
    code, out = cli()
    assert code == 0 and "audit" in out


def test_audit_clean_and_dirty(make_tree: MakeTree) -> None:
    root = make_tree({"AGENTS.md": "Short rules.\n"})
    code, out = cli("audit", "-C", str(root), "--no-color")
    assert code == 0 and "AGENTS.md" in out and "0 errors" in out

    (root / "AGENTS.md").write_text(f"{fake_github_token()}\n", encoding="utf-8")
    code, out = cli("audit", "-C", str(root), "--no-color")
    assert code == 1 and "possible GitHub token" in out
    assert fake_github_token() not in out


def test_audit_json_and_budget(make_tree: MakeTree) -> None:
    root = make_tree({"AGENTS.md": "word " * 200})
    code, out = cli("audit", "-C", str(root), "--json", "--budget", "50")
    data = json.loads(out)
    assert code == 1
    assert data["tokens_per_session"]["codex"] > 50
    assert data["summary"]["errors"] == 1


def test_scan_never_prints_terms(make_tree: MakeTree) -> None:
    root = make_tree(
        {"restricted/terms.txt": "zebracode\n", "notes.md": "the zebracode plan\n", "ok.md": "x"}
    )
    code, out = cli("scan", "-C", str(root), "--no-color", "--lines")
    assert code == 1
    assert "notes.md" in out and "zebracode" not in out and "lines 1" in out
    code, out = cli("scan", "-C", str(root), "--by-term", "--no-color")
    assert "term L1" in out and "zebracode" not in out
    code, out = cli("scan", "-C", str(root), "--json")
    assert json.loads(out)["total_hits"] == 1 and "zebracode" not in out


def test_scan_without_terms_is_an_error(make_tree: MakeTree) -> None:
    code, _ = cli("scan", "-C", str(make_tree({"a.md": "x"})))
    assert code == 2


def test_scan_paths_argument(make_tree: MakeTree, monkeypatch: pytest.MonkeyPatch) -> None:
    root = make_tree({"restricted/terms.txt": "hit\n", "a/x.md": "hit", "b/y.md": "hit"})
    monkeypatch.chdir(root)
    code, out = cli("scan", "a", "--no-color")
    assert code == 1 and "a/x.md" in out and "b/y.md" not in out


def test_check_gate(make_tree: MakeTree) -> None:
    root = make_tree(
        {
            "restricted/terms.txt": "zebracode\n",
            ".agentignore": "restricted/\n",
            ".cursorignore": "",
            "AGENTS.md": "fine\n",
        }
    )
    code, out = cli("check", "-C", str(root), "--no-color")
    assert code == 1 and "out of date: .cursorignore" in out
    assert cli("sync", "-C", str(root), "--no-color")[0] == 0
    code, out = cli("check", "-C", str(root), "--no-color")
    assert code == 0, out
    (root / "notes.md").write_text("zebracode\n", encoding="utf-8")
    code, out = cli("check", "-C", str(root), "--no-color")
    assert code == 1 and "notes.md" in out and "zebracode" not in out
    code, out = cli("check", "-C", str(root), "--no-color", "--no-terms", "--quiet")
    assert code == 0 and out == ""


def test_sync_dry_run_and_check(make_tree: MakeTree) -> None:
    root = make_tree({".agentignore": "restricted/\n", "GEMINI.md": "x"})
    code, out = cli("sync", "-C", str(root), "--dry-run", "--no-color")
    assert code == 0 and "+restricted/" in out and not (root / ".geminiignore").exists()
    assert cli("sync", "-C", str(root), "--check")[0] == 1
    assert cli("sync", "-C", str(root))[0] == 0
    assert cli("sync", "-C", str(root), "--check")[0] == 0


def test_sync_without_agents(make_tree: MakeTree) -> None:
    code, out = cli("sync", "-C", str(make_tree({".agentignore": "x/\n"})))
    assert code == 0 and "no agents detected" in out


def test_init_end_to_end(make_tree: MakeTree) -> None:
    root = make_tree({"CLAUDE.md": "# Project\n"})
    code, out = cli("init", "-C", str(root), "--no-color")
    assert code == 0
    assert (root / ".claude/settings.json").is_file()
    assert "Restricted material" in (root / "CLAUDE.md").read_text(encoding="utf-8")
    code, out = cli("audit", "-C", str(root), "--no-color", "--project-only")
    assert code == 0, out


def test_init_dry_run_writes_nothing(make_tree: MakeTree) -> None:
    root = make_tree({})
    code, out = cli("init", "-C", str(root), "--dry-run")
    assert code == 0 and ".agentignore" in out
    assert not (root / ".agentignore").exists()


def test_agents_listing() -> None:
    code, out = cli("agents", "--no-color")
    assert code == 0 and "Claude Code" in out and ".cursorignore" in out


def test_config_error(make_tree: MakeTree) -> None:
    root = make_tree({"cleandesk.toml": "unknown = 1\n"})
    assert cli("audit", "-C", str(root))[0] == 2


def test_strip_removes_only_suspicious_characters(make_tree: MakeTree) -> None:
    hidden = "".join(chr(0xE0000 + ord(c)) for c in "do something else")
    family = "\U0001f468\u200d\U0001f469"
    root = make_tree({"AGENTS.md": f"Rules\u200b here.{hidden}\nKeep {family}.\r\n"})
    code, out = cli("strip", "-C", str(root), "--check", "--no-color")
    assert code == 1 and "AGENTS.md: 18 invisible character(s)" in out
    assert "something" not in out
    code, out = cli("strip", "-C", str(root), "--no-color")
    assert code == 0 and "removed 18" in out
    assert (root / "AGENTS.md").read_bytes().decode() == f"Rules here.\nKeep {family}.\r\n"
    assert cli("strip", "-C", str(root), "--check")[0] == 0


def test_init_without_agents_says_so(make_tree: MakeTree) -> None:
    code, out = cli("init", "-C", str(make_tree({})), "--no-color")
    assert code == 0 and "no agents detected" in out


def test_walk_without_git_honors_gitignore(make_tree: MakeTree) -> None:
    from cleandesk.project import walk_files

    root = make_tree(
        {".gitignore": "build/\n*.log\n", "build/x.txt": "x", "a.log": "x", "b.md": "x"}
    )
    assert sorted(walk_files(root)) == [".gitignore", "b.md"]


def test_broken_pyproject_is_not_fatal(make_tree: MakeTree) -> None:
    root = make_tree({"pyproject.toml": "[project\nname = ", "AGENTS.md": "ok\n"})
    assert cli("audit", "-C", str(root), "--project-only")[0] == 0


def test_scan_dot_and_relative_paths_with_C(
    make_tree: MakeTree, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_tree({"restricted/terms.txt": "hit\n", "src/a.md": "hit", "b.md": "hit"})
    monkeypatch.chdir(root)
    code, out = cli("scan", ".", "--no-color")
    assert code == 1 and "2 files with hits" in out
    monkeypatch.chdir(root.parent)
    code, out = cli("scan", "-C", str(root), "src", "--no-color")
    assert code == 1 and "src/a.md" in out and "b.md" not in out
    assert cli("scan", "-C", str(root), "missing.md")[0] == 2


def test_file_names_with_terms_are_masked(make_tree: MakeTree) -> None:
    root = make_tree({"restricted/terms.txt": "codeword\n", "notes/codeword-summary.md": "x"})
    for args in (("scan", "--no-color"), ("scan", "--json"), ("check", "--no-color")):
        code, out = cli(*args, "-C", str(root))
        assert code == 1 and "codeword" not in out and "[L1]-summary.md" in out
